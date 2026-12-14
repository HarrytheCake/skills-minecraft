"""Read explicitly selected, trusted voice presets. Cuts never supply executable arguments."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def init_profiles(path):
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        raise ValueError('FFmpeg unavailable; configure voices.example.json manually')
    engine = str(Path(ffmpeg).resolve())
    filters = subprocess.run([engine, '-hide_banner', '-filters'], capture_output=True, check=True, timeout=10)
    if not re.search(rb'\sflite\s', filters.stdout):
        raise ValueError('this FFmpeg lacks Flite; configure voices.example.json manually')
    profiles = {}
    for voice in ('slt', 'rms'):
        command = [engine, '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                   'flite=textfile={input}:voice=' + voice, '{output}']
        profiles['flite-' + voice] = dict(engine='cli', locale='en-US', command=command)
    with path.open('x', encoding='utf-8') as file:
        json.dump(profiles, file, indent=2, ensure_ascii=False)
        file.write('\n')
    print('Created flite-slt and flite-rms profiles. Preview a short sample before rendering a full edit.')


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate voice profile or field')
        result[key] = value
    return result


def load(path):
    path = path or os.environ.get('MC_NARRATION_PROFILES')
    if not path:
        raise ValueError('supply your trusted --profiles file or set MC_NARRATION_PROFILES')
    data = json.loads(Path(path).read_bytes(), object_pairs_hook=unique)
    if not isinstance(data, dict) or not data:
        raise ValueError('expected named voice profiles')
    for name, preset in data.items():
        if not re.fullmatch(r'[a-zA-Z0-9_-]+', name) or not isinstance(preset, dict):
            raise ValueError('expected a profile name and settings object')
        locale = preset.get('locale')
        if not isinstance(locale, str) or not re.fullmatch(r'[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]+)*', locale):
            raise ValueError(f'{name}: expected a locale such as en-US')
        if preset.get('engine') == 'windows':
            if set(preset) != {'engine', 'locale', 'speaker'}:
                raise ValueError(f'{name}: expected a Windows speaker and locale')
        elif preset.get('engine') == 'cli':
            if set(preset) - {'engine', 'locale', 'command', 'speaker', 'model'}:
                raise ValueError(f'{name}: unknown CLI setting')
            command = preset.get('command')
            if not isinstance(command, list) or not command or not all(isinstance(arg, str) and arg for arg in command):
                raise ValueError(f'{name}: expected a command argument array')
            if '{output}' not in command[1:]:
                raise ValueError(f'{name}: include a separate {{output}} argument')
            for arg in command[1:]:
                if arg not in ('{output}', '{speaker}', '{model}') and any(c in arg.replace('{input}', '') for c in '{}'):
                    raise ValueError(f'{name}: invalid command placeholder')
            for key in ('speaker', 'model'):
                if (key in preset) != ('{' + key + '}' in command[1:]):
                    raise ValueError(f'{name}: {key} needs both a value and a matching argument')
        else:
            raise ValueError(f'{name}: expected cli or windows engine')
        for key in ('speaker', 'model'):
            if key in preset and not valid_setting(preset[key]):
                raise ValueError(f'{name}: invalid {key}')
    return data


def valid_setting(value):
    return isinstance(value, str) and value.strip() and not value.startswith('-') and all(c.isprintable() for c in value)


def select(data, name, locale, model, speaker):
    if name not in data:
        raise ValueError('unknown voice profile; use --list-profiles')
    profile = data[name].copy()
    if locale and locale != profile['locale']:
        raise ValueError('profile locale mismatch; select a matching profile')
    for key, value in [('model', model), ('speaker', speaker)]:
        if value is not None:
            if key not in profile or not valid_setting(value):
                raise ValueError(f'invalid or unsupported --{key} for this profile')
            profile[key] = value
    return profile


def synthesize(folder, cues, preset):
    command = preset['command']
    executable = Path(command[0])
    if (not executable.is_absolute() or not executable.is_file() or
            executable.suffix.lower() in ('.bat', '.cmd') or not os.access(executable, os.X_OK)):
        raise ValueError('select an installed executable by absolute path, not a batch file')
    by_file = any('{input}' in arg for arg in command[1:])
    for cue in cues:
        if not cue['text']:
            continue
        number = cue['number']
        work = folder / f'cue-{number}'
        work.mkdir()
        output = work / 'speech.wav'
        text = cue['text'].encode('utf-8')
        if by_file:
            (work / 'input.txt').write_bytes(text)
        fields = {'{output}': str(output), '{speaker}': preset.get('speaker'), '{model}': preset.get('model')}
        argv = [str(executable)] + [fields.get(arg, arg.replace('{input}', 'input.txt')) for arg in command[1:]]
        try:
            subprocess.run(argv, cwd=work, input=b'' if by_file else text + b'\n', stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=120, check=True, shell=False)
        except (OSError, subprocess.SubprocessError):
            raise ValueError(f'cut {number}: TTS CLI failed or timed out; check the trusted profile and model') from None
        if not output.is_file() or output.is_symlink() or not output.stat().st_size:
            raise ValueError(f'cut {number}: TTS CLI did not produce a regular nonempty WAV')
        output.rename(folder / f'{number}.wav')
