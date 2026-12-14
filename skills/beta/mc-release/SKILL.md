---
name: mc-release
description: Prepare a first Minecraft mod release, check the tested jar against a destination before uploading, or reconcile an existing GitHub or Modrinth release without a duplicate submission.
metadata:
  status: beta
---

# Verify one release at a time

**Beta:** offline comparison against [GitHub Releases](https://docs.github.com/en/rest/releases/releases) and [Modrinth versions](https://docs.modrinth.com/api/operations/getprojectversions/). The [checker](scripts/release_check.py) covers stable, single-target Fabric jars with exact Minecraft pins, and common-side Forge or NeoForge add-ons against the exact host jar they were tested with. Live services *(unchecked)*. Quilt, Fabric version ranges, prereleases, packs and CurseForge need manual comparison.

1. **Onboard the destination.** For each requested host, confirm repository owner, project ID, account permissions, audience and version policy. Inspect release triggers before pushing anything. For a new listing prepare the summary, licence, sources, icon rights, loader, game version, dependencies, support link and changelog. Have the user establish ownership and configure secrets privately. Creation, push, tag and publication are separate actions requiring permission. Stop at a draft if ownership or visibility is unclear.
2. **Test the deliverable.** A compile-only starter smoke jar proves neither mod loading nor gameplay. Use the runtime jar from a clean project build of reviewed sources. Install the actual runtime jar with the declared dependencies in a clean instance. Exercise the feature and negative control on each supported side. Test dedicated-server loading for common code with the user's EULA acceptance. Save the tested SHA-256, ID, version and game version **at test time** with the actual results, as in [the handoff](EVIDENCE.md). Don't generate test claims from the release candidate.
3. **Preview offline.** Compare the candidate and release notes using [the commands](EVIDENCE.md). Confirm the proposed tag, name, changelog and destination manually. Check a fresh complete listing including drafts and moderation states. `not-found-in-snapshot` is not proof of absence. A matching version, conflicting hash, ambiguous result or previous timed-out write means reconcile first; never blindly upload again.
4. **Separate review from publishing.** Deliver the candidate digest and blockers for a dry run. For an explicitly authorized release, repeat the comparison with the reviewed digest immediately before using the project's trusted release procedure. Review any change to notes, files, target or audience anew. Never replace an existing release file. The checker has no write or network operation.
5. **Verify independently.** Check visibility as the intended audience, refresh the listing, download the exact asset to a new location and compare its bytes. Confirm the visible notes, dependencies, compatibility and installation. Report published only with the visible URL, correct listing and matching tested bytes; otherwise report pending or mismatched. Record one sanitized receipt per destination. Publication never authorizes a social post.
