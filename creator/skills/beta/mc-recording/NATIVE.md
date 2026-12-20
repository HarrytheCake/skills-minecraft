# Experimental camera export (unchecked)

This route requires a separately built ImmersiveCinematics development adapter accepting `export.start` and returning `export.status`. It is **not** in the upstream release or bundled with this skill. If the matching build isn't available, use [real-time preview](PREVIEW.md) or [game-window capture](OBS.md) and report the different timing guarantee.

- Use a disposable private single-player world, closed to LAN, and a trusted build launched with `-Dic.cameraExport=true`. Use the [local WebUI token and FFmpeg setup](PREVIEW.md), including `ffprobe` and an FFmpeg build with `libx264rgb`. Allow disk space for lossless RGB video. A compatible adapter must write only under the game's `camera-exports` directory.
- Prepare one local JSON shot with `meta` and `timeline`, one `CAMERA` track and one continuous clip with explicit `start_time` and `duration`. Use only reviewed camera data: no triggers, rules, commands or unrelated tracks. Validate and preview the camera endpoints and the midpoint in the intended world. Close other editors, then reopen a fresh, idle WebUI preview screen. Confirm game ownership of the port and token. The control request sends the shot to this game only, replacing no saved script.
- Run [native_take.py](scripts/native_take.py) offline first. The interval starts at `--start` seconds, includes exactly `--frames` samples and must fit inside the clip. The maximum is 120 seconds at 1–60 fps. Width 1920 uses the capture hub's size; 1280 and 960 downscale it. A larger output doesn't add detail to a small game window.

  ```sh
  python scripts/native_take.py shot.json --game-dir '<absolute game folder>' --start 0 --frames 360 --fps 30 --width 1280
  ```

- Only for an approved take, repeat with `--record`. The adapter seeks to `start + frame / fps` and waits for fresh pixels before advancing. This controls camera time, **not** world ticks, physics, particles or audio. A stall or disconnect requires inspecting the local export folder before any retry. Close the WebUI to cancel; an interrupted file is not a deliverable.
- Require exit 0 and `PASS` for a new silent MP4 with the requested dimensions, decoded frame count and timestamps. Inspect camera positions, cuts, HUD, privacy and motion on playback. Verify ordinary preview still works after export. Use a separate game-window take for synchronized game audio.
