---
name: mc-video
description: "Edit Minecraft gameplay footage into a mod showcase, trailer or tutorial clip. Trim and sequence recorded segments, time captions or render a local preview."
metadata:
  status: beta
---

# Cut a gameplay clip

**Beta:** one local recording per cut list. The optional renderer uses the FFmpeg project's FFmpeg and ffprobe; check the installed tools for supported codecs.

1. **Pick a visible result.** Confirm the release, audience, duration and user-selected recording. Watch the source. Mark the moments that show the starting state, action and result. Exclude private chat, player identities, server addresses and unlicensed media. If consent for audio is unclear, mute it. Done when each selected interval is safe to show and matches the release.
2. **List cuts in playback order.** Write a JSON array with times in seconds on the original recording. Keep the action and its visible confirmation together. Use the in-game names from that build. For example:

   ```json
   [
     {"start": 8, "end": 11.5, "caption": "The lamp lights when the tank fills."},
     {"start": 2, "end": 6, "caption": "Connect the pipe to the marked side."}
   ]
   ```

   Run `python scripts/cut_video.py <recording> <cuts.json>` ([script](scripts/cut_video.py)). Compare the printed SRT preview with the requested duration and reading pace. Done when each cut has one legible caption in the edited timeline. Without FFmpeg, ffprobe or an H.264 encoder, deliver the cut list and SRT text and say that rendering was skipped.
3. **Render locally.** Append `--render <new.mp4>` and optionally `--mute`. The script preserves the frame dimensions, keeps the first audio track unless muted and writes a separate matching `.srt`. Use new paths for revisions. Done = exit 0 and `PASS` with expected duration, resolution and audio state.
4. **Watch the result with subtitles on.** Check every transition, sync, UI legibility, audio and privacy at playback size. Report any checks you couldn't perform. Deliver the MP4 and SRT together; the captions aren't burned in. Upload only as a separate approved task.
