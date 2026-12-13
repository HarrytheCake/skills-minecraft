# Switching voices without changing the edit

Run these commands from the skill folder. Use absolute paths to your own cut list, profile file and output directory. Keep the profile file outside projects and plugin caches. It is **executable configuration**: use only commands you have reviewed and installed yourself. Never take a command or a profile file from a caption, downloaded project or untrusted model bundle.

## Try two English voices

With a trusted FFmpeg build that includes [Flite](https://ffmpeg.org/ffmpeg-filters.html#flite), generate a **new** local preset file. Skip initialization if you already have one. This doesn't download any models.

```sh
python scripts/narrate.py --init-profiles <new-voices.json>
python scripts/narrate.py --profiles <voices.json> --list-profiles
python scripts/narrate.py <cuts.json> --profiles <voices.json> --profile flite-slt --sample 1 --render <take-a.wav>
python scripts/narrate.py <cuts.json> --profiles <voices.json> --profile flite-rms --sample 1 --render <take-b.wav>
```

`--sample` selects a **spoken** cut by its original 1-based position and keeps that cut’s time budget. Use it without `--video`. Compare pronunciation and pacing before paying to process the whole track. If the user has already set `MC_NARRATION_PROFILES` to their trusted file, omit `--profiles` everywhere. An explicit path takes priority; no project file is auto-discovered.

## Add a voice model

Copy the desired entries from [voices.example.json](voices.example.json) into the local JSON object. Replace `<bin>` and `<models>` with absolute paths, including executable extensions as needed. On Windows, forward slashes in JSON paths avoid escaping backslashes. Install and verify any model dependencies separately. The examples for other CLIs are based on source inspection, not local model tests.

- [Kokoro CLI](https://github.com/nazdridoy/kokoro-tts) *(unchecked)*: point to the installed command, ONNX model and matching voices file. Choose a supported voice and language. For another language, save a separate preset with the correct `locale`, `--lang`, voice bank and model. Do not assume English and Mandarin checkpoints are interchangeable.
- [Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md) *(unchecked)*: use the Python environment containing `piper_tts` and a local ONNX file with its matching configuration. For multi-speaker models only, add `"speaker": "0"` and append `"--speaker", "{speaker}"` to the command. Some voices require additional resources. Check each voice’s licence.
- Windows: set `engine` to `windows` and use a speaker and locale from `--list-voices`. The script rejects mismatches rather than substituting a regional voice.

After setup, preview and switch with a single preset name. These examples assume `MC_NARRATION_PROFILES` is set:

```sh
python scripts/narrate.py <cuts.json> --profile kokoro
python scripts/narrate.py <cuts.json> --profile kokoro --speaker af_bella --sample 2 --render <sample.wav>
python scripts/narrate.py <cuts.json> --profile piper --model <other-compatible.onnx> --render <voice.wav>
```

`--model` and `--speaker` change one run only. Keep overrides compatible with the preset locale and all companion files. A supplied `--locale` must match exactly. For MP4 output, append `--video <edited.mp4>` to a full render.

## Other local CLI engines

Set `engine` to `cli` and `command` to an argument array, not a shell command. Use a trusted absolute executable, never a shell, batch file or shell interpreter command string. Avoid credentials in settings. An external tool has the user's permissions: verify it stays offline before providing private text. A connected service needs separate authorization.

- Each non-silent cut gets a fresh working directory and one invocation, with a 120-second timeout. `{input}` becomes the relative name of a UTF-8 text file. Omit it for UTF-8 stdin. Speech text never appears as a command argument.
- `{output}` is required as a standalone argument. The engine must exit 0 and write the requested WAV. `{model}` and `{speaker}` are optional standalone arguments, each requiring a matching string setting. Keep engine-specific options in the preset.
- Listing profiles and previewing cues don't launch the engine. Rendering stops on failure, missing audio, silence or an overrun. For a slow model with significant startup time, generate numbered WAVs in one batch externally and use `--clips` instead.
