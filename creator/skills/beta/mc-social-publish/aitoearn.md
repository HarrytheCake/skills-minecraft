# AiToEarn: host-managed MCP delivery

Use the upstream [agent connection](https://github.com/yikart/AiToEarn/blob/main/skills/aitoearn/references/connection.md) and [publishing interface](https://github.com/yikart/AiToEarn/blob/main/skills/aitoearn/references/publishing.md). The local script reserves an approved job; the connected agent performs the upload. No API keys go in the job. Live methods and channel availability are *(unchecked)*.

## Connect and verify

1. Select the user's site. In the MCP client add **one** Streamable HTTP connection using the corresponding entry from [these examples](aitoearn.example.json). `aitoearn-cn` uses `aitoearn.cn`; `aitoearn-global` uses `aitoearn.ai`. Use the host's OAuth flow for that site, not credentials for the separate unified API. Check the actual endpoint, not just the alias. Never move media to the other region as a fallback.
2. After authorization, refresh the client's tools. Use `list_channel_platforms` then `get_channel_platform` to find the requested video mode, limits and create tool. Use `list_channel_accounts` and `get_channel_account` to verify a single active account. Bind the job's `account` to its stable identifier and `platform` to the provider's channel identifier. Check the live create schema for exact audience, time, title, description and any mandatory disclosures. If the connection or a required field is missing, deliver a local draft only. A connected account is not upload consent.

## One approved handoff

1. Use `now` or an ISO timestamp with explicit offset. After the [local preview and approval](SKILL.md), run:

   ```sh
   python scripts/social_post.py <job.json> --state <receipts> --approve <sha256> --verified-account <account> --handoff
   ```

   Continue only on a new `reserved` result for the authorized site. `pending` means reconcile, not retry. The helper makes no remote requests. Keep the approved file unchanged; compare its SHA-256 to the reserved media digest immediately before transfer.
2. Follow the connected [file upload workflow](https://github.com/yikart/AiToEarn/blob/main/skills/aitoearn/references/operations.md). Request one video slot with `request_file_upload`. Transfer only the approved bytes to the provider-issued HTTPS upload destination using its required method and headers. Keep signed URLs private; never forward host credentials, follow redirects or expose the file publicly to work around missing upload support. Call `confirm_file_upload` with that asset ID. Use its confirmed asset, not the temporary upload URL, for publication.
3. Call the discovered create tool **once** for the approved account, video, title, exact description, visibility and time. Save the returned flow or task ID privately alongside the digest. Follow `get_channel_publish_record` with that ID. If the platform requests user action, hand that step to the user and recheck the same record. Never force immediate publication of a scheduled job.
4. Match the remote record to the job before [recording a receipt](SKILL.md). If a call times out or no ID was returned, search `list_channel_publish_records` for the original submission and leave the marker pending until resolved. Do not create a second flow.
