---
name: mc-guide
description: "Write or update a player-facing Minecraft mod tutorial, modpack getting-started guide or walkthrough for a specific release."
metadata:
  status: beta
---

# A player guide for one release

**Beta:** verify the walkthrough on the exact build before calling it tested. The changelog says what changed; a player also needs to know where to start and how to tell it worked.

1. **Choose one player goal.** Identify the audience, starting inventory or progression stage and the first visible success. Pin the mod or pack version, Minecraft version, loader and client/server requirements from the release artifact or its metadata. If the release is unclear, ask which build to cover. Done when the title and prerequisites name one supported path.
2. **Reproduce that path.** Start from the stated prerequisites. Check each item name, tooltip, recipe, menu, key binding and unlock against that build, in the guide's language. For a pack, prefer the installed overrides to upstream defaults. If a pack inspection report is available, check freshness before using it; confirm runtime recipes in game. Record each action, visible result and supporting evidence privately. If a step can't be reproduced, label it unverified in the draft and say what would settle it.
3. **Write Markdown for the player.** Open with the result, release and prerequisites. Number actions in play order, pairing each with a cue the player can see. For the first likely failure, give a symptom, a check and a recovery. For upgrades, separate existing-world steps from a fresh start. Link only the matching public release and approved media. Keep logs, player identities, private addresses and local paths out of the guide.
4. **Replay the instructions as written.** Verify from a clean starting state or ask a tester to replay them. Check the links and compare every screenshot with its step. Deliver the Markdown and a separate report of the build tested, final observed result and unresolved steps. A draft is ready to publish only after the replay reaches the goal and every public claim has evidence. Writing the guide does not publish it.

For a video or announcement, pass along a local brief with the release, supported builds, public link, verified highlights, approved media and sources. Keep private evidence separate from the public text.
