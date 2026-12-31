# Upload an original video to Bilibili

Run from this skill folder with Python 3.9+ and its standard library. This route uses [Bilibili Open Platform](https://open.bilibili.com/doc/) directly. No CLI installation, browser cookies or SDK required. Tested offline with simulated HTTPS responses. Live authorization and delivery are *(unchecked)*.

## Prepare the brief offline

Copy [video.example.json](video.example.json) to `staging/brief.json` beside the final MP4. For an approved public post, change `provider` to `open` and `visibility` to `public`. For private uploads use [the biliup route](VIDEO.md) instead. Remove the YouTube object for Bilibili alone. A Bilibili-only native job can omit `release_url`. Replace all examples and write the Chinese summary using the [drafting guide](VIDEO.md).

- Use one original, public, immediate video. Keep `no_reprint` true to prohibit reposting. Stop at a draft if you need scheduling, repost attribution, extra disclosure fields or another audience.
- Use a title under 80 characters, a complete description under 250 including download link and credits, and comma-joined tags under 200. The helper accepts 1–10 tags of up to 20 characters each.
- Optionally add `"cover": "cover.jpg"` inside `bilibili`. Place the PNG or JPEG beside the brief. Check dimensions of at least 960 × 600 and size up to 5 MiB. Review the actual file and any embedded metadata. The checker reads dimensions and hashes the bytes.
- Check [video requirements](https://open.bilibili.com/doc/4/0c532c6a-e6fb-0aff-8021-905ae2409095), including the 4 GB limit and duration under five hours. Review the video, sound, privacy, credits and rights in full.

## Connect one account

An app operator needs an approved web application with `USER_INFO` and `ARC_BASE` and a [registered callback](https://open.bilibili.com/doc/4/aac73b2e-4ff2-b75c-4c96-35ced865797b). Use a private interactive terminal. Supply these environment variables through a secret manager or protected local session. Keep credentials, tokens and callback URLs out of briefs, logs, the repository and chat.

| Variable | Value |
|---|---|
| `BILIBILI_CLIENT_ID` | Application client ID |
| `BILIBILI_CLIENT_SECRET` | Application secret |
| `BILIBILI_REDIRECT_URI` | Registered HTTPS callback URL without query or fragment, for authorization |
| `BILIBILI_TOKEN_FILE` | New absolute filename inside an existing private directory outside staging |

Run [the authorization helper](scripts/bilibili_auth.py), open the printed consent link privately, check the account and scopes, then paste the full returned URL at the hidden terminal prompt. Use a callback you control that preserves the code and state. Disable callback and HTTP query logging. [OAuth exchanges](https://open.bilibili.com/doc/4/eaf0e2b5-bde9-b9a0-9be1-019bb455701c) use sensitive query parameters.

```sh
python -IB scripts/bilibili_auth.py authorize
python -IB scripts/bilibili_auth.py account
python -IB scripts/video_post.py categories --verified-account OPENID
```

Use the app-specific [openid](https://open.bilibili.com/doc/4/feb66f99-7d87-c206-00e7-d84164cd701c) printed by `account` in the brief's `account` field and instead of OPENID below. Select a [second-level category](https://open.bilibili.com/doc/4/4f13299b-5316-142f-df6a-87313eaf85a9) and enter its ID as a string. The numeric website UID is for the separate biliup route only.

Run `python -IB scripts/bilibili_auth.py refresh` before expiry, one operator at a time. Use a new authorization file if access has expired or a refresh outcome is uncertain. A managed environment may supply `BILIBILI_ACCESS_TOKEN` instead of the token file for API calls. The client ID and secret are still needed for [request signing](https://open.bilibili.com/doc/4/8673959e-f7bb-56e6-6e68-d225f971b81b).

## Review, submit and verify

```sh
python -IB scripts/video_post.py preview staging/brief.json --out review
```

Read `review/bilibili.txt` and `review/bilibili.json`. Show the destination, exact text, category, tags, rights, timing and media hashes. Obtain explicit permission for that exact post. Substitute its approval digest for DIGEST. Keep one writer, a persistent private state directory outside staging and free space for one MP4 copy. Never switch accounts or providers to retry an uncertain attempt.

```sh
python -IB scripts/video_post.py upload staging/brief.json --platform bilibili --verified-account OPENID --approve DIGEST --state receipts
```

[Archive handling](scripts/bilibili_video.py) checks the account and category, uploads any [cover](https://open.bilibili.com/doc/4/8243399e-50e3-4058-7f01-1ebe4c632cf8) and calls [the transfer helper](scripts/bilibili_upload.py). Cover signing follows the file-exclusion rule and needs live verification. Progress counts acknowledged [parts](https://open.bilibili.com/doc/4/733a520a-c50f-7bb4-17cb-35338ba20500) of up to 10 MiB. A transient error gets up to three attempts per part before [merge](https://open.bilibili.com/doc/4/0828e499-38d8-9e58-2a70-a7eaebf9dd64). If interrupted before the pending marker, restart the transfer from the beginning with the same approved command.

The script reserves the account immediately before [submission](https://open.bilibili.com/doc/4/f7fc57dd-55a1-5cb1-cba4-61fb2994bf0f). A BV ID means the submission was accepted. Repeating the upload command returns local state. Use [remote status](https://open.bilibili.com/doc/4/d9554788-dcef-f139-6217-b487d41c3826) to check moderation.

```sh
python -IB scripts/video_post.py status staging/brief.json --platform bilibili --verified-account OPENID --approve DIGEST --state receipts
```

Keep pending or mismatched attempts blocked. If a reply was lost, look up the exact video in Creator Center. For a definitive rejection follow [the reconciliation procedure](VIDEO.md#check-the-result). Only after verifying the published video, including the actual footage and cover, replace BV_ID with the observed ID and confirm. This checks the signed-in account, remote ID, metadata, open state and publication time before saving a local receipt. The API cannot prove a byte-for-byte match with your local media.

```sh
python -IB scripts/video_post.py confirm staging/brief.json --platform bilibili --verified-account OPENID --approve DIGEST --state receipts --confirm-id BV_ID
```
