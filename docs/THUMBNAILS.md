# Thumbnail candidates for Full

Research snapshot, 2026-12-14. Documentation and workflow inspection only. No models installed, screenshots uploaded or outputs ranked.

**Start with a real gameplay frame and typeset the title locally.** A tutorial showing a machine must preserve its actual ports, connections and UI. Keep those pixels on a separate foreground layer. If the screenshot needs more room for a headline, test **MOSS-Image-SFT** for a new background. Test **Krea 2 Turbo** for a series with a consistent visual style. For an approved hosted edit of the screenshot itself, try **GPT Image 2.6 Sunburst**. These are candidates, not measured winners.

For the local baseline, [mc-thumbnail](../creator/skills/beta/mc-thumbnail/SKILL.md) renders a real frame, title and small proof with FFmpeg. It accepts a separately approved background file; none of the generators below is connected automatically.

## Choose by footprint before downloading

Ask whether generating a new image improves on the screenshot. If a user declines a 10 GB model, offer the screenshot-only route or, with explicit permission for the input and cost, GPT Image directly without installing ComfyUI or downloading model weights. A hosted call still transfers data and may incur charges. For offline-only work, reuse existing local weights or stay with the screenshot. Compare the incremental download, installed dependencies and peak temporary space, not just the checkpoint size.

## What runs in ComfyUI

| Candidate | First experiment | Important limit |
|---|---|---|
| [OpenMOSS MOSS-Image-SFT](https://huggingface.co/OpenMOSS-Team/MOSS-Image-SFT) | Use the [native layout workflow](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/image_moss_image_t2i_bboxes.json) to reserve separate regions for a subject and title. [OpenMOSS](https://github.com/OpenMOSS/MOSS-Image) documents bounding boxes and text placement. The model card lists Chinese and English and Apache-2.0 for the weights. | This is text-to-image, not screenshot editing. [Comfy-Org's edit workflow](https://huggingface.co/Comfy-Org/MOSS-Image) adds a separate community LoRA. Review its licence and test fidelity separately. |
| [Krea 2 Turbo](https://www.krea.ai/krea-2-open-source) | Try the eight-step model with Comfy-Org's [style-reference workflow](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/image_krea2_turbo_int8_image_style_reference.json) for consistent lighting and palette. | [Krea's report](https://www.krea.ai/blog/krea-2-technical-report) describes reducing transfer of reference content. A style reference is not a geometry lock. The [community licence](https://www.krea.ai/krea-2-licensing) allows commercial use only below US$1 million in trailing annual revenue including commonly controlled affiliates; check terms and any adapter licence before use. |
| [GPT Image 2.6](https://developers.openai.com/api/docs/guides/image-generation) | Use Sunburst for precision edits, Flare for faster drafts. The [ComfyUI OpenAI partner node](https://github.com/Comfy-Org/ComfyUI/blob/master/comfy_api_nodes/nodes_openai.py) supports annotation-guided editing. | Hosted even when ComfyUI runs locally. Confirm provider, cost and permission to send the exact image and prompt. [OpenAI's services agreement](https://openai.com/policies/services-agreement/) assigns output rights subject to its terms; the customer must have input rights. Verify intermediary terms separately. |

## Cost and automation

- **Local:** No per-image API bill for local-only graphs. Budget for GPU time and storage. The selected [MOSS files](https://huggingface.co/Comfy-Org/MOSS-Image/tree/main) total about 13 GB (SFT INT8, W4A8 encoder, small VAE); the [Krea files](https://huggingface.co/Comfy-Org/Krea-2/tree/main) about 19.4 GB (Turbo INT8, FP8 encoder, VAE, style LoRA). These are downloads, **not VRAM requirements**. Measure peak GPU and system memory at the intended aspect ratio; check precision support before choosing weights.
- **Hosted:** [Sunburst](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst) and [Flare](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare) list the same direct API rates: US$5 text input, $8 image input and $30 image output per million uncached tokens. Actual usage varies. Price a partner-node run separately in ComfyUI; include discarded drafts.
- **Automation:** Review an API-format graph for external calls and custom nodes. Check installed nodes with `GET /object_info`, submit only approved jobs with `POST /prompt` (this queues execution), and retrieve `GET /history/{prompt_id}`. See [ComfyUI server routes](https://docs.comfy.org/development/comfyui-server/comms_routes). Never silently fall back from local to hosted.

## Pilot before choosing a default

Use the same cleared machine close-up and wide build shot. Compare a screenshot-only crop against each permitted route using the same title area and separate English and Simplified Chinese editions. Apply the same licensed fonts after generation. In a separate typography test ask for the exact title inside the image and count incorrect characters. Check each destination's current dimensions and file limits; use [YouTube's horizontal thumbnail guidance](https://support.google.com/youtube/answer/72431?hl=en) for long-form videos.

Reject invented features, wrong labels, exposed chat or illegible text at 320 × 180. Blind-rank the remaining options for subject recognition and readability. Count every attempt, elapsed time, agent tokens, manual corrections and cost per accepted thumbnail. Keep the screenshot baseline if generation does not improve the result.
