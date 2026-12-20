---
name: mc-recording
description: Record Minecraft gameplay with game audio in OBS, save a silent ImmersiveCinematics preview, or export a fixed-rate cinematic camera shot.
metadata:
  status: beta
---

# Record a gameplay take

**Beta:** uses SanZiNEO’s [ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics), [OBS Studio](https://github.com/obsproject/obs-studio) with [obs-websocket](https://github.com/obsproject/obs-websocket), and [FFmpeg](https://ffmpeg.org/). OBS Window Capture with game audio passed a live Windows test. Live preview and native export remain *(unchecked)*. Native export needs an experimental build, not the upstream release.

1. **Confirm the take.** Identify the approved private test world, build, window, camera, action, visible result, audio and duration with time on either side of the action. A request for a shot list or camera edit alone does not authorize recording. Hide chat, server details, names, overlays and notifications. Check the visible HUD and confirm the intended process owns the local port before connecting.
2. **Choose one source.** Run commands from this skill folder. Without a suitable game and recorder, deliver the cue sheet and name the blocker.
   - **Game sound or ordinary gameplay:** [isolated game-window recording](OBS.md). Use the optional Windows OBS controller only for a dedicated, preconfigured scene. On other setups, use the manual recording checks there.
   - **Silent, real-time preview:** [check the WebUI connection](PREVIEW.md). Run `python scripts/record_take.py <new-absolute.mp4> --seconds 12` offline. For an approved take, repeat with `--record`. Trigger playback separately after the next keyframe. Exit 0 and `PASS` verify a decodable silent MP4 with matching frame times, dimensions and duration; the preview can drop frames.
   - **Fixed camera timing, no audio:** [experimental native export](NATIVE.md). Use only with the matching opt-in adapter. The world keeps ticking; for real-time gameplay use the game-window route.
3. **Review before editing.** Describe untested routes as intended behavior, not successful captures. A packet check cannot prove audible sync, and a frame count cannot prove a camera pose. Play the take. Check action and outcome, smooth motion, privacy, start/end handles and any required audio. Retake missed cues, visible stalls or private frames. Hand off the build identity, local recording, usable source intervals in seconds, sound state and review gaps. Publishing is a separate decision.
