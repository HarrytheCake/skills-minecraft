---
name: mc-social-publish
description: "Preview, cross-post or schedule Minecraft announcements with AiToEarn MCP or Social-Auto-Upload (sau), or check whether a previous post went live."
metadata:
  status: beta
---

# Publish one approved destination at a time

**Beta:** integrates [yikart/AiToEarn](https://github.com/yikart/AiToEarn) and [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload). Live delivery is *(unchecked)*. Both are optional. A mod release does not authorize a social upload.

1. **Choose one route per account.** Use [AiToEarn MCP](aitoearn.md) for channels, audiences and schedules confirmed by the connected site, or [Social-Auto-Upload](SAU.md) for immediate public videos on supported CLI targets. Both accept one MP4 per job here. For an existing custom integration see [the adapter contract](ADAPTER.md). Without a provider, prepare the local preview only. For cross-posts, keep a separate job and status for each destination; never switch routes automatically after a failure.
2. **Prepare a private staging folder.** Verify the public release link, matching build, localized text, rights, account, media limits and audience. Review the entire clip and audio for private chat, player identities and addresses. Keep credentials outside staging. Save a UTF-8 job beside the selected media. Example:

   ```json
   {"provider":"aitoearn-global","platform":"youtube","account":"demo-channel",
    "visibility":"private","when":"now","title":"Tank indicator showcase",
    "text":"See the new tank indicator in action.","release_url":"https://example.org/releases/2",
    "media":["showcase.mp4"]}
   ```

3. **Preview locally.** Run `python scripts/social_post.py <job.json>` ([script](scripts/social_post.py)). Show the exact destination, title, description (`text`, blank line, `release_url`), media, visibility, time and SHA-256 for each job. If any required metadata can't be represented, stop with the draft rather than inventing defaults. For a preview, missing credentials or missing approval, report **not uploaded**.
4. **Deliver once.** Require authorization for the exact preview, including the provider receiving the media and any schedule. The digest identifies content; it isn't permission. Verify the signed-in account independently. Follow the selected provider guide with the same persistent, private `--state` directory on one runner. A changed job needs a fresh review. The publisher must never be selected by executable paths in staged data.
5. **Reconcile.** An upload, schedule, pending review or successful process exit is not a live post. After an uncertain result, check the original destination; don't resend. Preserve pending markers and receipts. For the two provider routes, only after independently matching the remote account, content, audience, timing and ID, record the result with `python scripts/social_post.py <job.json> --approve <sha256> --state <receipts> --confirmed published <post-id>` (or `scheduled` for a confirmed future job). This records an observation, not a network check. Verify schedules again on the platform after delivery. Report each outcome separately; never rerun a mod release to fix a post.
