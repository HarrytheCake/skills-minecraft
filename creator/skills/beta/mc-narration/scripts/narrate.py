"""Preview timed speech. Render with a voice profile, a Windows voice or numbered WAVs."""
import argparse
from array import array
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

# Isolated Python omits the installed skill's script directory from the import path.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice_profiles

RATE = 24000


def timeline(cuts, glossary):
    if not isinstance(cuts, list) or not cuts:
        raise ValueError('expected a nonempty cut list')
    if not isinstance(glossary, dict) or not all(k.strip() and isinstance(v, str) and v.strip()
                                                for k, v in glossary.items()):
        raise ValueError('expected a glossary of written terms to spoken forms')
    if glossary:
        terms = '|'.join(re.escape(k) for k in sorted(glossary, key=len, reverse=True))
        pattern = re.compile(r'(?<![A-Za-z0-9_])(?:' + terms + r')(?![A-Za-z0-9_])')
    cues = []
    at = 0
    for i, cut in enumerate(cuts, 1):
        start, end, caption = cut['start'], cut['end'], cut['caption']
        if not all(type(t) in (int, float) and math.isfinite(t) for t in (start, end)) or not 0 <= start < end:
            raise ValueError(f'cut {i}: invalid source interval')
        if not isinstance(caption, str) or not caption.strip() or len(caption.splitlines()) != 1:
            raise ValueError(f'cut {i}: missing one-line caption')
        text = cut.get('say', caption)
        if not isinstance(text, str):
            raise ValueError(f'cut {i}: expected plain speech text')
        if glossary:
            text = pattern.sub(lambda match: glossary[match[0]], text)
        stop = at + round((end - start) * 1000)
        if stop <= at or stop > 3600000:
            raise ValueError('use positive millisecond cues and at most one hour per session')
        cues.append(dict(number=i, start=at, end=stop, text=text.strip()))
        at = stop
    if not any(cue['text'] for cue in cues):
        raise ValueError('at least one spoken cue required')
    return cues


# Speech is data in a UTF-8 file, never interpolated into PowerShell or treated as SSML.
SPEECH = r'''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voices = $s.GetInstalledVoices() | Where-Object Enabled | ForEach-Object { $_.VoiceInfo }
    if (!(Test-Path -LiteralPath 'job.json')) {
        [Console]::OutputEncoding = [Text.Encoding]::UTF8
        $voices | ForEach-Object { Write-Output ($_.Culture.Name + ' ' + $_.Name) }
    } else {
        $job = Get-Content -LiteralPath 'job.json' -Raw -Encoding UTF8 | ConvertFrom-Json
        $matched = @($voices | Where-Object { $_.Name -ceq $job.voice -and $_.Culture.Name -ceq $job.locale })
        if ($matched.Count -ne 1) { throw 'Voice/locale mismatch' }
        $s.SelectVoice($matched[0].Name)
        foreach ($cue in $job.cues) {
            if (!$cue.text) { continue }
            $s.SetOutputToWaveFile((Join-Path $pwd ($cue.number.ToString() + '.wav')))
            $s.Speak([string]$cue.text)
            $s.SetOutputToNull()
        }
    }
} finally { $s.Dispose() }
'''


def native(folder, job=None):
    if os.name != 'nt':
        raise ValueError('Windows speech unavailable; supply local numbered WAVs with --clips')
    if job:
        (folder / 'job.json').write_text(json.dumps(job, ensure_ascii=False), encoding='utf-8')
    exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-Command', SPEECH], cwd=folder,
                            capture_output=True, timeout=300)
    if result.returncode:
        raise ValueError('Windows speech failed; check --list-voices for the exact name and locale')
    if not job:
        print(result.stdout.decode('utf-8-sig').strip())


def ffmpeg(*args):
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-xerror', *map(str, args)],
                   check=True, timeout=300)


def assemble(cues, clips, output):
    with wave.open(str(output), 'wb') as track:
        track.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        for cue in cues:
            number = cue['number']
            budget = (cue['end'] - cue['start']) * RATE // 1000
            data = b''
            if cue['text']:
                source = clips / f'{number}.wav'
                if not source.is_file() or source.is_symlink():
                    raise ValueError(f'cut {number}: missing regular {number}.wav')
                part = output.parent / f'pcm-{number}.wav'
                ffmpeg('-protocol_whitelist', 'file', '-f', 'wav', '-i', source, '-ac', '1', '-ar', RATE,
                       '-c:a', 'pcm_s16le', part)
                with wave.open(str(part), 'rb') as clip:
                    frames = clip.getnframes()
                    if frames > budget:
                        raise ValueError(f'cut {number}: {frames/RATE:.3f}s speech exceeds {budget/RATE:.3f}s; shorten or recut')
                    data = clip.readframes(frames)
                samples = array('h', data)
                if sys.byteorder != 'little':
                    samples.byteswap()
                if not samples or max(map(abs, samples)) < 32:
                    raise ValueError(f'cut {number}: silent voice clip')
            track.writeframes(data + bytes(budget * 2 - len(data)))


def probe(path):
    raw = subprocess.check_output(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-f', 'mov',
                                   '-show_entries', 'stream=codec_type,duration', '-of', 'json', str(path)], timeout=30)
    streams = json.loads(raw)['streams']
    video = next((s for s in streams if s['codec_type'] == 'video'), None)
    if video is None:
        raise ValueError('missing video stream')
    audio = next((s for s in streams if s['codec_type'] == 'audio'), None)
    return float(video['duration']), audio


def mux(source, track, result, duration, mix):
    length, audio = probe(source)
    if not abs(length - duration) <= 0.1:
        raise ValueError('edited video and narration timeline durations differ')
    routes = ['-map', '1:a:0']
    if mix:
        if not audio:
            raise ValueError('no game audio to mix')
        routes = ['-filter_complex', '[0:a:0]volume=0.2[game];[1:a:0][game]amix=inputs=2:duration=first:normalize=0,alimiter=latency=1[a]',
                  '-map', '[a]']
    ffmpeg('-protocol_whitelist', 'file', '-f', 'mov', '-i', source, '-protocol_whitelist', 'file', '-i', track,
           '-map', '0:v:0', *routes, '-c:v', 'copy', '-c:a', 'aac', '-map_metadata', '-1', '-map_chapters', '-1', result)
    length, audio = probe(result)
    if not audio or not all(abs(t - duration) <= 0.1 for t in (length, float(audio['duration']))):
        raise ValueError('narrated MP4 failed duration or audio check')


def render(cues, args, preset=None):
    target = args.render.absolute()
    movie = target.with_suffix('.mp4')
    if target.suffix.lower() != '.wav' or any(p.exists() or p.is_symlink() for p in ([target, movie] if args.video else [target])):
        raise ValueError('choose a new .wav and, for video, a free matching .mp4 path')
    duration = cues[-1]['end'] / 1000
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp)
        if preset and preset['engine'] == 'cli':
            voice_profiles.synthesize(folder, cues, preset)
        elif preset or args.voice:
            voice = preset['speaker'] if preset else args.voice
            native(folder, dict(voice=voice, locale=args.locale, cues=cues))
        track = folder / 'voice.wav'
        assemble(cues, args.clips.absolute() if args.clips else folder, track)
        with wave.open(str(track), 'rb') as wav:
            if wav.getnframes() != cues[-1]['end'] * RATE // 1000:
                raise ValueError('unexpected narration length')
        outputs = [(track, target)]
        if args.video:
            result = folder / 'narrated.mp4'
            mux(args.video.absolute(), track, result, duration, args.mix_game)
            outputs.append((result, movie))
        for source, dest in outputs:
            with source.open('rb') as src, dest.open('xb') as out:
                shutil.copyfileobj(src, out)
    print(f'PASS: {duration:.3f}s {args.locale}, {len(cues)} cues, WAV, video={bool(args.video)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cuts', type=Path, nargs='?')
    listing = parser.add_mutually_exclusive_group()
    listing.add_argument('--list-voices', action='store_true', help='list installed Windows voices')
    listing.add_argument('--init-profiles', type=Path, metavar='NEW.json', help='create two local FFmpeg Flite presets')
    listing.add_argument('--list-profiles', action='store_true', help='list presets without running an engine')
    parser.add_argument('--profiles', type=Path, help='trusted local profiles JSON (or MC_NARRATION_PROFILES)')
    parser.add_argument('--model', help='override the selected profile’s model for one run')
    parser.add_argument('--speaker', help='override the selected profile’s speaker for one run')
    parser.add_argument('--sample', type=int, metavar='N', help='preview or render just spoken cut N, numbered from 1')
    parser.add_argument('--locale')
    parser.add_argument('--glossary', type=Path)
    parser.add_argument('--render', type=Path, metavar='NEW.wav')
    engine = parser.add_mutually_exclusive_group()
    engine.add_argument('--profile', help='select a reusable voice, model and locale by name')
    engine.add_argument('--voice')
    engine.add_argument('--clips', type=Path)
    parser.add_argument('--video', type=Path, metavar='EDITED.mp4')
    parser.add_argument('--mix-game', action='store_true')
    args = parser.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    try:
        if args.list_voices:
            with tempfile.TemporaryDirectory() as tmp:
                native(Path(tmp))
            return
        if args.init_profiles:
            voice_profiles.init_profiles(args.init_profiles)
            return
        if args.list_profiles:
            for name, profile in voice_profiles.load(args.profiles).items():
                print(f"{name}\t{profile['locale']}\t{profile['engine']}\t{profile.get('speaker', '')}")
            return
        preset = None
        if args.profile:
            preset = voice_profiles.select(voice_profiles.load(args.profiles), args.profile, args.locale,
                                           args.model, args.speaker)
            args.locale = preset['locale']
        elif args.profiles or args.model is not None or args.speaker is not None:
            parser.error('--profiles, --model and --speaker require --profile for narration')
        if not args.cuts or not args.locale:
            parser.error('provide cuts and --locale or --profile')
        if args.mix_game and not args.video or args.video and not args.render:
            parser.error('--mix-game requires --video; --video requires --render')
        if args.render and not (preset or args.voice or args.clips):
            parser.error('choose --profile, --voice or --clips for rendering')
        glossary = json.loads(args.glossary.read_bytes()) if args.glossary else {}
        cues = timeline(json.loads(args.cuts.read_bytes()), glossary)
        if args.sample is not None:
            if args.video or not 1 <= args.sample <= len(cues) or not cues[args.sample - 1]['text']:
                parser.error('--sample needs a spoken cut number and cannot be used with --video')
            cue = cues[args.sample - 1]
            cues = [dict(cue, start=0, end=cue['end'] - cue['start'])]
        if args.render:
            render(cues, args, preset)
        else:
            print(json.dumps(cues, ensure_ascii=False, indent=2))
    except (ValueError, OSError, TypeError, KeyError, OverflowError, wave.Error, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
