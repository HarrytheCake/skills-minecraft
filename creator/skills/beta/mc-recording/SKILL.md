---
name: mc-recording
description: Record Minecraft gameplay or a cinematic take for editing. Capture a local ImmersiveCinematics H.264 preview or plan a game-only recording with sound.
metadata:
  status: beta
---

# Record a gameplay take

**Beta:** uses [SanZiNEO’s ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) game preview and [FFmpeg](https://ffmpeg.org/). Synthetic video tested; live game capture *(unchecked)*. A real-time preview can drop frames. This is not native offline export.

1. **Choose the take.** Identify the build, world, action cue, camera, expected result and duration including handles before and after the action. Use a private test world with permission to record. Hide chat, server details, player names, private overlays and notifications. Check the visible HUD before capture. A request for a shot list or camera edit alone does not authorize recording.
2. **Choose the source.** For a silent shot with a compatible H.264 game preview, use the local recorder below. For gameplay sound, unsupported previews or ordinary gameplay, use a trusted recorder set to the game window and only approved game audio. Disable desktop, microphone and unrelated sources. Check a short sample for the intended window, levels and sync. If no suitable recorder or game is available, deliver the cue sheet, not imaginary footage.
3. **Capture.** Start just before the action; keep playback continuous and the camera active until the take ends. For the local recorder, run these commands from the skill folder with a new absolute output path:

   ```sh
   python scripts/record_take.py <new.mp4> --seconds 12
   python scripts/record_take.py <new.mp4> --seconds 12 --record
   ```

   The first command is offline. Only use `--record` for the approved take after confirming the intended local game owns the WebUI session. It starts at the next keyframe, not at a timeline marker. Trigger playback separately. Exit 0 and `PASS` verify a silent, decodable MP4 with matching frame times, dimensions and duration. On failure see [connection and timing limits](PREVIEW.md).
4. **Review before editing.** Play the take; check the action and outcome, smooth motion, privacy, start/end handles and any required audio. Retake missed cues, visible stalls or private frames. Hand off the build identity, local recording, usable source intervals in seconds, sound state and review gaps. Never publish as part of capture.
