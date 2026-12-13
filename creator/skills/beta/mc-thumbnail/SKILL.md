---
name: mc-thumbnail
description: Make a Minecraft video thumbnail or mod showcase cover from a real screenshot or video frame. Typeset English or Chinese titles and compare local or generated backgrounds.
metadata:
  status: beta
---

# Make a legible cover

**Beta:** uses [FFmpeg](https://ffmpeg.org/ffmpeg-filters.html) with drawtext and bbox. Local composition only. Optional GPT Image or ComfyUI backgrounds are separate handoffs, not automatic uploads or downloads.

1. **Pick an honest frame.** Use the tested build and a user-approved screenshot or timestamp showing the actual result. Remove chat, identities, unrelated UI and private details. Keep the subject above the bottom quarter. Confirm rights to the imagery and font. Check the destination's current aspect ratio and file limit. This preset is for horizontal 16:9 covers only.
2. **Try the no-model route first.** Use one short title in the audience's language, not an unverified claim. From the skill directory preview [the job](scripts/thumbnail.py):

   ```sh
   python scripts/thumbnail.py <clip.mp4> --at 4.5 --title "Gravel to Flint" --font <bold.ttf>
   ```

   For a local PNG or JPEG omit `--at`. The default layout center-crops to fill, with a dark title band. To show the entire original frame inset above the title, add `--background <approved.png>` using a local backing image. See [background choices](BACKGROUNDS.md) only if the direct frame is insufficient.
3. **Render.** Add `--render <new.jpg>` and optionally `--max-bytes <limit>`. The default 2,000,000 bytes is a working budget, not a platform guarantee. Use a licensed font covering every glyph. Exit 0 and `rendered-needs-review` mean a 1280×720 JPEG and a `-small.jpg` proof were produced. Shorten an overflowing title rather than shrinking below readable size. Make a new output for each language.
4. **Compare both sizes.** At 320×180, can a viewer recognize the subject and read the exact title at a glance? At full size compare ports, connections, UI and text against the original. Reject missing glyphs, misleading edits, unsafe crops and private overlays. Hand off the reviewed full JPEG, hash, source time, licence notes and review gaps. Never submit automatically.
