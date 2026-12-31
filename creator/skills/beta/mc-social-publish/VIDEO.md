# One video for YouTube and Bilibili

Use [video_post.py](scripts/video_post.py) with Python 3.9+ for immediate uploads. One MP4 can have separate titles, descriptions, tags, categories and approvals. Every command below runs from this skill folder. Private submissions were verified on YouTube and the biliup web route. Public delivery and the native Bilibili API remain *(unchecked)*. The offline preview needs no accounts.

## Write the two drafts

1. Put a copy of [video.example.json](video.example.json) beside the final MP4 as `brief.json` in private staging. Replace every example value. Remove either platform object for a single destination. For a native Bilibili-only video without a release, omit `release_url`. Otherwise use a public HTTPS release link free of credentials and query parameters.
2. Review the actual footage, sound, release page and build. Write each title and summary in the intended language. Lead with the visible change, then name one thing the viewer can try. Adapt the Chinese phrasing to the audience. Avoid claims the clip or release cannot support. Optional `highlights` are separate bullets. Put accurate attribution in `credits` when needed. The script appends any supplied download link and credits with English labels for YouTube and Chinese labels for Bilibili. It does no machine translation.
3. Choose a current category ID on each site. Use 1–10 short tags. Check rights, private information, audience, AI disclosures and any platform-specific requirements. Both examples default to private. Use Bilibili for original work only. Its Open Platform route requires explicitly approved public visibility. Stop at draft if a required field, schedule or disclosure cannot be represented.
4. Run the preview into a new folder.

```sh
python -IB scripts/video_post.py preview staging/brief.json --out review
```

Open each UTF-8 `.txt` for the exact description and `.json` for the entire post, including account, visibility, media hash and approval digest. Edit the brief and preview again in a fresh folder to make changes. The review files are output only. Show the final draft and get explicit authorization per destination. A digest alone grants no permission.

## Submit one approved draft

Use one operator and the same private state folder outside staging for all runs. Keep the approved brief and original MP4 unchanged until confirmed. Allow space for one temporary video copy. Do not mix this route with another uploader for the same post.

**YouTube.** Verify the channel ID in Studio. Choose `private`, `unlisted` or `public` and explicitly set the audience, synthetic media and subscriber notification switches. Enable the YouTube Data API and provide a current OAuth access token privately via `YOUTUBE_ACCESS_TOKEN` with the `youtube.readonly` and `youtube.upload` scopes. Never paste it into chat or the brief. [The backend](scripts/youtube_video.py) checks [the signed-in channel](https://developers.google.com/youtube/v3/docs/channels/list) and sends [video metadata](https://developers.google.com/youtube/v3/docs/videos/insert) and one streamed MP4 using a [resumable session](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol). It makes a single transfer attempt. Check actual visibility in Studio, including any API project restrictions.

```sh
python -IB scripts/video_post.py upload staging/brief.json --platform youtube --verified-account CHANNEL_ID --approve YOUTUBE_DIGEST --state receipts
```

**Bilibili Open Platform.** For an explicitly public job only, change the provider to `open` and visibility to `public`. Follow [BILIBILI.md](BILIBILI.md) for the app-specific account, limits, cover, submission and moderation checks. The native route uses Python alone.

**Private Bilibili uploads.** Use `"provider": "biliup"`, replace the account with a numeric UID string and omit the cover. Older jobs without a provider keep their original CLI route and approval format. Never change routes to retry an uncertain attempt. Use a separately installed, trusted [biliup CLI](https://github.com/biliup/biliup) only where permitted. Verify `biliup upload --help` supports the [upload options](https://github.com/biliup/biliup/blob/a1fd802d2d83063833da54dbbaca3916df1b6acc/crates/biliup/src/uploader/bilibili.rs). Handle login privately with biliup. Confirm the actual UID in Creator Center and keep the login JSON and executable outside staging. The script checks the local login's token and cookie UIDs against the approved UID. This cannot establish whether the session is still valid. Check the chosen category, tags, original-work declaration and `no_reprint` setting. The CLI receives metadata as command arguments. For private jobs verify `upload --help` supports `--is-only-self`. The helper passes `--submit=web --is-only-self=1`. Check `biliup --user-cookie ABSOLUTE_LOGIN_JSON show BV_ID` for `is_only_self` equal to 1 and no schedule. Keep the full response private. If the submission lacks an ID, find the exact title and time with `list` on the same account. It may refresh its private login file.

```sh
python -IB scripts/video_post.py upload staging/brief.json --platform bilibili --verified-account UID --approve BILIBILI_DIGEST --state receipts --biliup ABSOLUTE_EXECUTABLE --cookies ABSOLUTE_LOGIN_JSON
```

## Check the result

An attempted submission leaves a pending marker. Repeating the same command with the same state returns its status. A changed draft for that account stays blocked. On timeout or lost response, inspect the original dashboard. Keep the marker while uncertain, including during moderation. If definitively rejected, reconcile the failed attempt with the operator before archiving its marker. Do not change state folders to retry.

After independently matching the account, video, title, description, visibility and completed processing or moderation, record the observed ID. Use `bilibili` and its BV ID for the second destination. Confirmation records a local receipt. The native Bilibili route also checks remote status before recording it. Private videos stay private.

```sh
python -IB scripts/video_post.py confirm staging/brief.json --platform youtube --verified-account CHANNEL_ID --approve YOUTUBE_DIGEST --state receipts --confirm-id VIDEO_ID
```

Report each result separately. A local receipt records the operator's observation at that time.
