---
name: mc-pack-ci
description: "Set up or fix release automation for a Minecraft modpack: packwiz (refresh, hashes, packwiz-installer update channel), .mrpack and CurseForge exports, GitHub releases, Modrinth uploads, checking a release after it's out. Use when automating a modpack's releases or when a pack update, export or upload fails."
metadata:
  status: beta
---

# Modpack CI with packwiz

**Beta:** drafted from one real modpack: a packwiz pack, an update channel for packwiz-installer users, `.mrpack` releases on GitHub and Modrinth, and a check after every release. That pack uses its own exporter; the template's `packwiz modrinth export` route hasn't been run here yet.

**For a packwiz pack, pushing is releasing:** packwiz-installer players update from the branch's `pack.toml` URL at their next launch. The agent changes and checks the pack freely, but **asks the user before every push to that branch**, and before any upload or manual release run.

Files:
- [`templates/pack-release.yml`](templates/pack-release.yml): check, export `.mrpack`, GitHub release, Modrinth upload or dry run.
- [`scripts/ci_check.py`](scripts/ci_check.py): index freshness, hashes, download hosts, `.gitattributes`, workflow hygiene. The same script ships with `mc-mod-ci`.
- [`scripts/modrinth_upload.py`](scripts/modrinth_upload.py): uploads once per version, with a dry run that tests the token without creating anything.
- [`scripts/pack_drift.py`](scripts/pack_drift.py): lists files that differ between an export and the instance it came from.

## Steps

1. **Settle the channels with the user:**
   - **packwiz-installer:** a branch whose `pack.toml` URL players' launchers read.
   - **`.mrpack` on Modrinth / GitHub:** for launchers that import packs.
   - **CurseForge zip:** CurseForge-hosted mods only, see Rules.

   Write down which branch is the update channel, where the version lives (`pack.toml` `version`) and where the changelog lives. Done when they're in the project's agent file.
2. **Keep the pack byte-exact:**
   - packwiz hashes raw bytes, so add `<pack folder>/** -text` to `.gitattributes`.
   - Run `packwiz refresh` after every hand edit.
   - Keep built files and exports (`*.mrpack`, `*.zip`) out of git.
3. **Add the workflow.** Copy the template, fill in every `EDIT:` line, and copy the two scripts into the repo. The check step gates everything. A version that's already released keeps its file, and the run warns instead.
4. **Token:** the user stores a Modrinth personal access token ("Create versions") as the repository secret `MODRINTH_TOKEN`, and the project ID or slug as the variable `MODRINTH_ID`. Non-release runs only dry-run the upload, so a broken token shows up before release day.
5. **Check before every release:** `python scripts/ci_check.py .` (Python 3.11+). Done = no ERR, and every WARN fixed or explained. Then test an install from the pack, as players get it, in an empty folder:
   - `packwiz serve` locally, or the branch URL after the push;
   - run `packwiz-installer-bootstrap.jar -g -s client <url>/pack.toml`;
   - confirm every file in the index arrived with its hash.
6. **Compare with the instance** when quests, scripts or configs are edited in a live instance: close the game, then run `python scripts/pack_drift.py <pack.mrpack> <game folder>` on the finished export, with a `--watch <path>` for every other folder people edit. An export that copies a fixed list of files silently ships the old copy of anything edited since. Done = exit 0, or every listed file explained to the user.
7. **Release:** ask the user, bump `version` in `pack.toml`, `refresh`, commit, push to the channel branch. Done when, once it's out:
   - the branch's raw `pack.toml` is the new one;
   - the GitHub release, its `.mrpack` and the Modrinth version have the same file hash;
   - an install from the published URL matches the index.

## Server packs

Only for a pack that also ships a server. A pack whose players join someone else's server skips this section. *(Unchecked here: the drafting pack is client-only.)*

1. **Flag each entry's side:** packwiz `side = "client" | "server" | "both"`; the `.mrpack` gets `env` from it. Run `python ../mc-sides/scripts/side_check.py --pack <folder> --mods <mods folder> --online`. Done = no ERR, and every WARN fixed or explained.
2. **Server install:** in an empty folder, put the loader's server launcher and run `packwiz-installer-bootstrap.jar -g -s server <url>/pack.toml`. Check that no client-only mod arrived.
3. **Boot it:** `eula=true`, start the server, wait for `Done (`, then `stop`. Done = a clean stop and none of the server-only crash lines `mc-crash-diagnosis` lists.
4. **Join it** with a client install of the same version. Done = the player gets in with no missing-mod or registry-mismatch disconnect.

## Rules

- **Every mod the pack points at is published before the pack.** A pack that names a missing file breaks every player's update.
- **One version, one file.** Never replace a released `.mrpack`. Fix forward.
- `.mrpack` downloads must come from `cdn.modrinth.com`, `github.com`, `raw.githubusercontent.com` or `gitlab.com` (Modrinth's upload check). Files from anywhere else are bundled as overrides, and bundling needs the licence to allow it (`mc-licence-check`). `ci_check.py` lists the hosts.
- CurseForge modpack zips list only CurseForge-hosted mods. Anything else is bundled under CurseForge's third-party rules *(unchecked: read them before exporting)*.
- Configs players change go in the pack as defaults they keep, using `preserve = true` or a defaults mod. The pack only replaces files it owns.
- Personal data stays out: player names, UUIDs, server addresses, profiler links and caches from the dev instance.
