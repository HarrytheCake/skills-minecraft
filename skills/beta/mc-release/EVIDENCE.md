# Release handoff

Keep the record with your local test evidence. Use the identity and SHA-256 of the **tested** jar, not a rebuilt file. Add `checks` only after exercising each applicable side; a build-only report is insufficient. Example shape (the digest placeholder is deliberately unusable):

```json
{"id":"gravel_press","version":"0.1.0","minecraft":"26.1.2","sha256":"<tested sha256>","checks":{"client":"pass","server":"pass"}}
```

For a Forge or NeoForge add-on, also record the tested `"loader"` (`forge` or `neoforge`), the exact `"loader_version"` and the tested host jar's `"host_sha256"`, and add `--host <tested host jar>` to every run below. The add-on must require Minecraft, the loader and its host on both sides with ranges that include the tested versions. Keys may be bare or quoted; a dependency without `side` counts as `BOTH`, the loaders' default. Dotted keys and lines the checker can't read are refused: compare those by hand. Nested jars and classes shared with the host are refused: never bundle the host.

From this skill directory, use absolute input paths. Run once per destination:

```sh
python scripts/release_check.py <runtime.jar> --tested <test.json> --notes <notes.md> --provider github --project <owner/repo> --tag <tag>
python scripts/release_check.py <runtime.jar> --tested <test.json> --notes <notes.md> --provider modrinth --project <project-id>
```

- Save the returned `preview_sha256`. It covers the local notes, jar hashes, identity, tag if applicable and destination. It is not an authorization token. On recheck append `--preview-sha256 <original-digest>`.
- Append `--snapshot <releases.json>` with a saved JSON array from the provider's release list or project versions endpoint. Combine all relevant pages, check the account has access to non-public records and verify pending submissions separately. The checker matches one exact tag or version and filename. Never treat a missing item, error or stale response as permission to post.
- After publication also append `--download <separately-downloaded.jar>` with the original preview digest and new snapshot. `listing-and-download-match` only confirms listing fields and local bytes. A private repository can return an uploaded asset. Check actual visibility and links separately. Never run a downloaded jar merely to compare it.
- For targets outside the helper's scope compare project, tag/version, audience, exact loader/game combinations, declared dependencies, runtime filename, byte size and independent SHA-256 manually. Record what could not be checked.
