# Generate a status section without owning the whole README

## Choose the evidence

| Claim | Evidence to link | What it does not establish |
|---|---|---|
| Declared target | Loader metadata, `gradle.properties`, pack manifest | Successful build |
| Built | CI job for this commit and loader, with an artifact | A working client or server |
| Tested | Test report for the same artifact, game, loader and side | Public availability |
| Released | Listed file for that exact version and channel | Every combination of the listed targets |

Prefer one row per artifact or module. Give `Built`, `Tested` and `Released` separate columns only when those signals exist. Link failures as well as passes. Mark gaps **unknown**, not unsupported or passing. Use roadmap checkboxes only for tracked work. Source milestones and progress from the issue tracker, not branch names. Keep a live badge for CI instead of committing a snapshot of a transient run.

## Update from a snapshot

1. Choose the authoritative source. For Modrinth, get the public [project versions response](https://docs.modrinth.com/api/operations/getprojectversions/) for the intended project. Confirm the scope, freshness and project ID. Run [the collector](scripts/collect_status.py) against that saved array:

   ```sh
   python scripts/collect_status.py <versions.json> --project <id> --out <new-table.md>
   ```

   It lists public releases with files, including the channel, newest first. It retains each version's target lists together. Add `--lang zh-CN` for Chinese headings. Review this external data before committing. For CurseForge or GitHub Releases use their published file lists instead. For libraries, modules and non-Minecraft projects render a table from their own manifests. Keep any collector specific to one repository in that project, not in the installed skill.
2. Agree on the generated region. Add exactly one marker pair on separate lines at the intended location, outside code fences. Preserve the surrounding prose. Keep captions and manual overrides outside the region.

   ```md
   <!-- AUTO:compatibility:start -->
   <!-- AUTO:compatibility:end -->
   ```

3. Preview with [the updater](scripts/update_readme.py), then repeat with `--write` only after reviewing the diff. Use `--check` in CI. Replace `compatibility` with the marker name for another section. Empty content or malformed, duplicate, nested or absent markers must stop the update.

   ```sh
   python scripts/update_readme.py <README.md> compatibility <table.md>
   python scripts/update_readme.py <README.md> compatibility <table.md> --check
   python scripts/check_readme.py <README.md>
   ```

4. Automate the check, not publication. For [the read-only Actions template](templates/update-readme.yml), copy the three helpers together into the target project's `scripts/` directory, save the snapshot as `docs/versions.json`, set the public `MODRINTH_PROJECT_ID` repository variable and place the workflow under `.github/workflows/`. Use the project's approved action pins and paths. Keep a reviewed snapshot in the repository or regenerate from local metadata; refreshing a remote snapshot is a separate release step. When data is missing, preserve the last reviewed table and report the gap. Re-run on each translation. Done = a second generation gives no diff, the checker exits 0, and only the intended regions changed.
