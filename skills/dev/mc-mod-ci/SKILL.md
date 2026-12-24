---
name: mc-mod-ci
description: "Set up or fix automated build and release for a Minecraft mod: GitHub Actions builds, GitHub releases, publishing to Modrinth and CurseForge, secrets, version bumps. Use when adding CI or auto-publishing to a mod, or when a release workflow fails or publishes the wrong thing."
---

# Mod CI and auto-publishing

Used on a dozen single mods with GitHub releases, and on one mod with 14 loader and version builds sent to CurseForge from GitHub Actions. Publishing a **mod** to Modrinth, and the `mc-publish` step in the template, are *(unchecked)* here.

**Publishing is public and hard to undo:** a version on Modrinth or CurseForge is downloaded, cached and mirrored within minutes. The agent sets things up and runs dry runs freely, but **asks the user before any step that publishes for real**: the first push that triggers a release, a manual workflow run, or an upload by hand.

Files: [`templates/build-release.yml`](templates/build-release.yml) (build on every push, release once per version, optional Modrinth/CurseForge). [`scripts/ci_check.py`](scripts/ci_check.py) checks a repo's release setup (Python 3.11+ for its packwiz part).

## Steps

1. **Settle the release model with the user:**
   - **Where the version lives:** one place, usually `gradle.properties`. Every other place reads it from there.
   - **What triggers a release:** a push to the release branch with a new version (the template's way), or a tag, or a GitHub release made by hand.
   - **Where it goes:** GitHub Releases, Modrinth, CurseForge.
   - **Who holds the tokens.**

   Done when each answer is written in the project's agent file.
2. **Make the build reproducible first.** `./gradlew build` must pass on a clean checkout with only the JDK(s) the template installs. Built jars go in `build/libs/` and stay out of git.
3. **Add the workflow.** Copy the template and fill in every `EDIT:` line. Pull requests build but never release. The release job asks for `contents: write`; everything else reads only. Re-running a released version skips instead of failing or overwriting.
4. **Tokens:**
   - The user creates them: a Modrinth personal access token with "Create versions"; a CurseForge API token from their account's API tokens page.
   - The user stores them as **repository secrets**. Project IDs go in repository **variables**.
   - The agent never asks for a token in chat and never writes one into a file.
5. **Check:** `python scripts/ci_check.py .` Done = no ERR. Then let one pull request or branch push run: it builds and doesn't release.
6. **First real release:** ask the user, bump the version, push to the release branch. Done when the release page, the Modrinth/CurseForge version and the jar hashes all match the build artifact, and the release notes say what changed.

## Rules

- **One version, one set of files.** Never replace a released file. Fix forward with a new version.
- **A mod that a pack or another mod depends on is published before the thing that uses it.**
- Check the publish actions' and plugins' current versions on their READMEs before copying: `Kira-NT/mc-publish` (GitHub Action), or the Gradle plugins `me.modmuss50.mod-publish-plugin`, `com.modrinth.minotaur` and `net.darkhax.curseforgegradle`. Pick one route per platform.
- Multi-loader or multi-version builds publish each jar with its own loaders and game versions. Don't let one jar's metadata stand for all of them.
- CurseForge and Modrinth review new projects, and CurseForge holds new files for approval. "Published" means visible on the project page, not "the workflow passed".

## CurseForge without a publish action

A small script against the official [Upload API](https://support.curseforge.com/support/solutions/articles/9000197321-curseforge-upload-api) is enough. What a real 14-file release showed:

- **Name the versions.** Send `gameVersionNames`, such as `["1.20.4", "Fabric", "Client"]`. Looking up numeric IDs failed: one version name didn't resolve to exactly one ID.
- **Test with one held file.** Upload a single jar with `releaseType: "alpha"` and `isMarkedForManualRelease: true`, after the user agrees. It proves the token can upload to this project; reading the version list only proves the token is valid.
- **One jar per upload,** each with its own loader and version. Keep the returned file ID as the receipt: it means submitted, not approved.
- **Never retry an unclear answer.** After a timeout or a missing ID, look at the project's Files page first, or the file goes up twice.
- **Keep credentials narrow.** Put the token in a GitHub environment limited to the release branch, and gate the upload job on a repository variable the user switches on for that release.
- **Check the jar against CurseForge's file policy before submitting.** In that release, self-test classes and code that contacts a server address set at run time had to come out first.
