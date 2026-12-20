# Platform adapter contract

For an existing custom adapter, omit both `provider` and `title` from the [job](SKILL.md). After local preview and explicit approval, use `python scripts/social_post.py <job.json> --approve <sha256> --adapter <absolute-adapter.py> --state <receipts>`. Repeating that command on a pending job queries status without resubmitting.

Use an operator-installed Python program outside the staging folder. The helper runs it with `python -I` once per action. It has the operator's permissions. Review it before use. Keep credentials in a secret store or protected environment variables, never in the job, output, receipt or logs.

Read one UTF-8 JSON object from stdin. Write one JSON object to stdout and exit 0 on success. Every request contains `action`, `key` (the preview digest) and `post` (the preview object, including the ordered `media` list of `{name, sha256}` pairs). Reject unknown platforms, accounts, fields, unsupported visibility, schedules or media and missing credentials. Use only the selected platform's supported API.

| Action | Required behavior | Response |
|---|---|---|
| `check` | Read-only. Authenticate, verify the exact destination and validate the job, including time zone. | `{"platform":"demo","account":"demo-channel","ready":true}` with the authenticated values |
| `publish` | The extra `media_dir` holds verified copies for this call only. Send `text` and `release_url` with the ordered media. Honor the approved settings exactly. Use the key for idempotency and persist the key-to-remote-ID mapping before returning. | `{}` on acceptance; exit nonzero on error |
| `status` | Read-only. Match the remote account, content, audience, timing and stable post ID. Confirm publication from the intended audience's view. | Exactly `{"key":"<same digest>","id":"<stable post ID>","status":"published"}` or `scheduled`. For submission only: `{"key":"<same digest>","status":"accepted"}` or `moderating`. Return `{}` for uncertainty. |

A successful exit or transfer checkpoint proves no publication. For an unconfirmed result the helper fails closed and keeps the pending marker. Before repeating the command, check that the original marker still exists; otherwise stop and investigate manually. On a pending or scheduled job the helper calls only `check` and `status`. A schedule can advance to `published` only with the same ID. If the service returns just a task ID, keep the mapping privately and wait for a stable post ID before confirming.
