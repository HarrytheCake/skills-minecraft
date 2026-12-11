---
name: mc-sides
description: "Keep a Minecraft mod or modpack right about client and server sides: client code on dedicated servers, declaring a mod's side (Fabric environment, NeoForge dist/displayTest), networking when one side lacks the mod, pack side flags (packwiz side, .mrpack env, Modrinth client_side/server_side), server packs. Use when a mod or pack must run on a server, is client-only, or a server crashes with 'invalid dist' or 'Cannot load class'."
metadata:
  status: beta
---

# Client and server sides

**Beta:** drafted from client-only mods and a client-only modpack, with loader behaviour and messages read from the loader jars, and real mods' metadata from Fabric 1.20.4 and NeoForge 1.21.1 instances. Server-side mod work hasn't been done with it yet.

Most mods ship one jar for both sides. That jar only works on a dedicated server if no client-only class is loaded there, and a singleplayer test can't show that: singleplayer runs the server inside the client, where client classes exist. Facts and messages are in [`REFERENCE.md`](REFERENCE.md). [`scripts/side_check.py`](scripts/side_check.py) checks jars, packwiz packs and `.mrpack` files.

## Steps

1. **Name the mod's side** from what it does:
   - **Client-only:** rendering, HUD, screens, keybinds, client config. It works on servers that don't have it.
   - **Server-only:** commands, world generation, server logic that vanilla clients can join.
   - **Both:** new blocks, items, entities, menus or packets. Both sides must have it.

   Also note whether each side *must* have it, or whether it's optional (vanilla clients or servers can still connect). Done when side and must/optional are written down for the mod, or per mod for a pack.
2. **Declare it** so loaders and launchers act on it:
   - **Fabric:** `"environment"` in `fabric.mod.json`. Client-only mods also get `client` entrypoints only.
   - **NeoForge:** `@Mod(value = ID, dist = Dist.CLIENT)` for client-only code (1.21+), `displayTest` in the mods.toml (does the server need it, and in which version), and `side` on each dependency.
   - **Modrinth/CurseForge:** the project page's client/server fields.

   Done when the metadata and the page agree with step 1.
3. **Keep client code off the server:**
   - Anything under `net.minecraft.client` lives in client-only classes, reached only from a client entrypoint, a `Dist.CLIENT` class or event handler, or behind a dist check that runs before the class is touched.
   - Fabric: Loom's split client/common source sets make this a compile error *(unchecked here)*.
   - Shared code may *name* client types only inside code that never runs on the server.
4. **Networking with one side missing:**
   - Register every packet on both sides.
   - Before sending, check that the other side has the mod/channel. For an optional mod, the player must still be able to join without it.
   - Never trust client data the server didn't ask for.

   Done when joining with the mod missing on the other side is either allowed and safe, or refused with a clear message.
5. **Prove it on a real server:** follow `mc-dev-client-test`'s server smoke run: boot a dedicated server, load a world, run the mod's commands or tick its blocks, stop. For a mod that should be client-optional, also join a server without it. Done = the server log has no `invalid dist` / `Cannot load class` / mod errors, and each tested combination is listed.
6. **Packs:**
   - Set each entry's side: packwiz `side`, `.mrpack` `env`.
   - Run `python scripts/side_check.py --pack <folder> --mods <mods folder> --online` (or `--mrpack <file> --online`). Add `--sides client` for a pack whose players only join other people's servers. `--pack` needs Python 3.11+.
   - Then boot a **server install** of the pack (packwiz-installer `-s server`) and join it with a **client install**.

   Done = no ERR, every WARN fixed or explained, and both installs ran.

## Rules

- Singleplayer passing proves nothing about a dedicated server. Only a server boot does.
- The jar's own metadata is what the loader acts on. A Modrinth page's side fields are the author's statement and are often loose for libraries. When they disagree, test, then fix whichever is wrong.
- Fabric skips a mod whose `environment` doesn't match the side ("… environment disabled" in the log). A jar that doesn't declare its side is loaded everywhere, which is how client-only jars crash servers.
- A client-only pack (players join someone else's server, e.g. a Paper server) never installs server-side. Its side flags matter only for launchers, so `--sides client` is the honest check.
