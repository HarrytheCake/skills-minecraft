---
name: mc-video-review
description: Review a finished Minecraft video before posting. Check black or frozen footage, sound and sync, SRT captions against the edit, and the matching thumbnail.
metadata:
  status: beta
---

# Review the final export

**Beta:** local [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) and [ffprobe](https://ffmpeg.org/ffprobe.html) check technical delivery. A clean scan cannot judge the gameplay, speech or rights.

1. **Select the delivery files.** Use the actual final MP4 after narration or mixing, not the raw take. Confirm the intended dimensions, duration, byte limits and whether sound is required or the file must have no audio track. This checker expects one video, at most one audio track and no other tracks. For unsupported files or missing tools, report which checks remain manual.
2. **Scan locally.** From this skill folder run [the checker](scripts/review_video.py) with the confirmed requirements, for example:

   ```sh
   python -I scripts/review_video.py <final.mp4> --audio required --size 1280x720 --duration 12 --srt <edit.srt> --cuts <cuts.json> --thumbnail <cover.jpg> --sheet <new.png>
   ```

   Use `--audio forbidden` for a silent export without an audio track. Omit optional checks only when inapplicable; record missing deliverables. `--max-bytes` limits the MP4; `--cover-max-bytes` overrides the 2,000,000-byte working limit for the 1280×720 JPEG. `--sheet` writes a private 3×3 sample sheet without external captions. Keep the JSON from stdout and exit code.

   Supply numbered UTF-8 SRT with `HH:MM:SS,mmm --> HH:MM:SS,mmm` and blank lines between cues. With `--cuts`, supply the original JSON array of `{start, end, caption}` objects (source seconds). Each **edited** cue must match the accumulated, individually rounded millisecond durations and exact caption, not the spoken override. Matching durations cannot prove the right source shots were used.
3. **Resolve the result.** Exit 2 blocks review: fix the input, tool or delivery mismatch and rescan. Duration and audio/video endpoints allow 100 ms. Exit 1 (`inspect-events`) needs a decision for every event. Watch around each start time: black ≥0.35 s, freeze ≥2 s or silence ≥1 s may be intentional. Listen for distortion near full scale and missing speech on quiet tracks; sample peaks aren't a loudness or clipping verdict. Record intentional exceptions with reasons. Exit 0 (`technical-pass`) clears only the supplied technical checks.
4. **Watch and listen in full.** Compare the demonstrated actions and results to the tested build. Check subtitle readability and sync with action, pronunciation, mix and transitions. Inspect the cover at full and phone size. Check chat, names, coordinates, notifications, music, voices and asset permissions. A sheet can miss a single private frame. Mark anything not seen, heard or verified as pending for a reviewer.
5. **Hand off evidence.** Keep input hashes, the report, decisions and outstanding items together. Recheck changed media before reuse. Only mark media reviewed when all requested files and manual checks are accounted for and issues resolved. This is not permission to post.
