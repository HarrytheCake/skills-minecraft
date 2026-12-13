# Social-Auto-Upload: local CLI delivery

This route uses [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) and its [CLI](https://github.com/dreammis/social-auto-upload/blob/main/docs/CLI.md) as a separate installation. It can operate a signed-in browser. Live behavior is *(unchecked)*. Only use it for accounts the user controls where the platform permits automation.

## Supported jobs

Use `provider: sau`, `platform` set to `douyin`, `xiaohongshu`, `kuaishou` or `youtube`, `visibility: public`, `when: now` and one MP4. Set `account` to the user's verified local alias. Use only a title, description and release URL that the target accepts unchanged. The helper supplies `--visibility=public` for YouTube. For the others the CLI doesn't expose an equivalent control: verify public defaults before proceeding. If the audience is uncertain, stop at preview. Private, scheduled and multi-part posts need another route. Bilibili is excluded because that CLI path can download an additional uploader.

1. Have the operator install the upstream CLI separately and verify its absolute executable path. Check `sau <platform> upload-video --help` against the approved fields. The operator handles `sau <platform> login --account <alias>` privately outside the project. Keep the browser profile and session files outside staging. Never ask for cookies in chat or bypass a verification challenge.
2. Confirm the **actual signed-in channel** in the platform dashboard. The CLI's `check` only validates a session. Preview one job using [the shared procedure](SKILL.md); show the alias, channel and public visibility. No grant for this exact public post means no upload.
3. After approval and independent account verification, run:

   ```sh
   python scripts/social_post.py <job.json> --approve <sha256> --state <receipts> --verified-account <alias> --sau <absolute-sau-executable>
   ```

   This runs `check`, verifies a temporary copy against the preview, marks the attempt and invokes `upload-video` once. Keep the same state directory. The helper suppresses CLI logs because they may contain account data. A failed preflight does not submit. A timeout after submission starts leaves the job pending.
4. Check the platform dashboard for the matching result. `pending` alone proves neither publication nor failure. Verify the actual account, title, description, video, visibility and moderation outcome before [recording the post ID](SKILL.md). Keep uncertain attempts pending instead of starting another upload.
