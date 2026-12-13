# Optional backgrounds

Use a locally cleared PNG or JPEG and keep the real gameplay frame in front. A plain background is enough for a busy UI. Compare the result to the screenshot-only proof before spending tokens, bandwidth or money.

- **No large download:** if the user wants generation, an approved [GPT Image](https://developers.openai.com/api/docs/guides/image-generation) request can produce a background without local weights. Agree on the provider, prompt, image inputs and cost first. Prefer a text-only request that sends no screenshot. A hosted node remains remote even in a local editor.
- **Already installed:** use a trusted [ComfyUI](https://github.com/Comfy-Org/ComfyUI) graph. Consider [MOSS-Image](https://github.com/OpenMOSS/MOSS-Image) for layout or [Krea 2](https://www.krea.ai/krea-2-open-source) for style. These are candidates *(unchecked)*. Verify graph nodes, network behavior, licences and the incremental size of missing weights. Never install a graph or switch to a remote provider just because a local node is missing.

Example brief: “Horizontal 16:9 background only, dark slate and soft copper rim lighting around the edges. Quiet, low-detail center for a gameplay inset. Leave the bottom quarter dark. No text, logos, UI or invented game objects.” Adapt the palette to the release. Keep the exact title in local typography.

Inspect the returned file before passing it as `--background`. If unavailable, stay with the direct screenshot or deliver the brief. Report which route actually ran.
