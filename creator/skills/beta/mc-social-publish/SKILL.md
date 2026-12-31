---
name: mc-social-publish
description: "Write YouTube and Bilibili descriptions and upload approved videos. Preview, cross-post or schedule Minecraft announcements with AiToEarn MCP or Social-Auto-Upload (sau), or check whether a previous post went live."
metadata:
  status: beta
---

# Publish one approved destination at a time

**Beta:** [YouTube Data API](https://developers.google.com/youtube/v3/docs/videos/insert) and [Bilibili Open Platform](https://open.bilibili.com/doc/) support the [localized video workflow](VIDEO.md). [biliup](https://github.com/biliup/biliup) remains an explicit alternative. This skill also integrates [yikart/AiToEarn](https://github.com/yikart/AiToEarn) and [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload). Private uploads have been verified on YouTube and via biliup. Public delivery is *(unchecked)*. All providers are optional. A mod release does not authorize a social upload.

**YouTube or Bilibili video?** Follow [the video guide](VIDEO.md) from draft to confirmation for YouTube or [the native Bilibili uploader](BILIBILI.md) for OAuth, category lookup, optional cover, upload and moderation checks. For the other routes use the steps below.

1. **Choose one route per account.** Use [AiToEarn MCP](aitoearn.md) for channels, audiences and schedules confirmed by the connected site, or [Social-Auto-Upload](SAU.md) for immediate public videos on supported CLI targets. Both accept one MP4 per job here. For an existing custom integration see [the adapter contract](ADAPTER.md). Without a provider, prepare the local preview only. For cross-posts, keep a separate job and status for each destination; never switch routes automatically after a failure.
2. **Prepare a private staging folder.** Verify the public release link, matching build, localized text, rights, account, media limits and audience. Review the entire clip and audio for private chat, player identities and addresses. Keep credentials outside staging. Save a UTF-8 job beside the selected media. Example:

   ```json
   {"provider":"aitoearn-global","platform":"youtube","account":"demo-channel",
    "visibility":"private","when":"now","title":"Tank indicator showcase",
    "text":"See the new tank indicator in action.","release_url":"https://example.org/releases/2",
    "media":["showcase.mp4"]}
   ```

3. **Preview locally.** Run `python scripts/social_post.py <job.json>` ([script](scripts/social_post.py)). Show the exact destination, title, description (`text`, blank line, `release_url`), media, visibility, time and SHA-256 for each job. If any required metadata can't be represented, stop with the draft rather than inventing defaults. For a preview, missing credentials or missing approval, report **not uploaded**.
4. **Deliver once.** Get explicit approval per destination for the exact preview, including the route and any schedule. A digest identifies content; it isn't permission. Verify the signed-in account independently. Use the chosen route's guide, a trusted executable selected outside staged data and one writer with the same persistent, private `--state` directory. Keep each original job and its media unchanged. After an edit, recheck the changed inputs and get fresh approval before any new submission.
5. **Resume by destination.** Check the original job and state before any retry, even after edits. Report each outcome separately. A failed post never calls for repeating the mod release.

| Evidence | Next step |
|---|---|
| Failed preflight, known no submission started | Repair the cause, recheck account, preview and approval, then retry only this destination. |
| Reserved, accepted, moderating, timed out or interrupted | Reconcile the original submission. Preserve markers and receipts. Never resend or switch routes. A new digest is blocked while that platform/account is unresolved; older empty markers can block all destinations. Check aliases yourself. If state is missing or uncertain, stop and ask the operator. |
| Scheduled | Verify again after the scheduled time. Keep the same stable post ID. A schedule isn't publication. |
| Published | Verify the intended audience can see the matching content and ID. A cached receipt records an earlier observation, not current visibility. |

For AiToEarn and SAU, after independently matching the account, content, audience, timing and stable post ID, record the observation with `python scripts/social_post.py <job.json> --approve <sha256> --state <receipts> --confirmed published <post-id>` (or `scheduled` for a verified schedule). This makes no network check. For custom adapters use [status reconciliation](ADAPTER.md). Keep simulations in disposable, separate state; report them as simulations only, never as live evidence.
