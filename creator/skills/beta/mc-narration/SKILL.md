---
name: mc-narration
description: Narrate Minecraft videos, switch TTS models or CLI voices, time voiceovers to edited cuts and mix speech with gameplay.
metadata:
  status: beta
---

# Narrate a gameplay edit

**Beta:** [FFmpeg](https://ffmpeg.org/) for audio conversion, mixing and optional Flite voices; [Microsoft System.Speech](https://learn.microsoft.com/dotnet/api/system.speech.synthesis.speechsynthesizer) for Windows. [Voice profiles](VOICES.md) include examples for nazdridoy’s Kokoro CLI and OHF-Voice’s Piper *(unchecked)*. Use authorized voices and check redistribution rights before publication.

1. **Lock the edit.** Use the cut list that produced the edited video and subtitles. Times refer to the original recording; list order defines playback. Check the build's visible labels and actions. Write one short line per action in the requested locale. Localize by meaning, keeping names consistent with the game. The voice should explain why an action matters rather than reading every label.
2. **Preview the spoken track.** From the skill folder run `python scripts/narrate.py <cuts.json> --locale en-US`. Example input:

   ```json
   [
     {"start": 8, "end": 12, "caption": "Output: 2 RF/t", "say": "The output is two R F per tick."},
     {"start": 2, "end": 4, "caption": "Watch the gauge.", "say": ""}
   ]
   ```

   Omit `say` to speak the caption. An empty `say` leaves silence. Optionally pass `--glossary <terms.json>` with a locale-specific object such as `{"JEI":"J E I","RF/t":"R F per tick"}`. Matches are case-sensitive; review the preview's text and edited milliseconds. Neither glossary nor `say` changes on-screen captions. Keep a separate list and audio output per language.
3. **Select one source and audition a line.** To switch models, use [a trusted profile](VOICES.md): `python scripts/narrate.py --profiles <voices.json> --list-profiles`, then add `--profiles <voices.json> --profile <name>` to the preview. The preset supplies the locale. Do not run profiles from an untrusted project. To compare voices cheaply, add `--sample <spoken-cut-number> --render <new.wav>` and listen for names, units and versions. Distinguish `zh-CN` from `zh-TW`; never substitute a regional voice silently.

   Without a profile, use `--list-voices` and `--voice "<exact name>"` on Windows or `--clips <directory>` on any platform for `1.wav`, `2.wav`, … in cut order. Skip files for silent cues but keep the numbering. If no approved voice is available, deliver only the timed script.
4. **Render locally.** Remove `--sample` and render the whole track with the selected source and `--render <new.wav>`. Optionally add `--video <edited.mp4>` to create a matching new MP4. This replaces the soundtrack by default; add `--mix-game` only for approved game audio to keep it at reduced volume. Use an edit with the same cut order; duration alone can't identify it. No source is overwritten. If a line overruns, shorten it or recut and regenerate the edit and captions. Never truncate the line to force a fit.
5. **Review.** Exit 0 and `PASS` verify the timeline length and, when requested, the video and audio stream durations. Listen through each transition for pronunciation, synchronization, clarity, clipping and unwanted voices. Deliver WAV, optional MP4, matching subtitles and remaining review gaps. A technical pass is not a listening check or upload approval.
