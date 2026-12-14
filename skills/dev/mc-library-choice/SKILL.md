---
name: mc-library-choice
description: "Choose library mods and APIs for a Minecraft mod or modpack by scope: loader API + mixins for simple content, or libraries for config, UI, transfer, multiblocks, rendering (Flywheel, Veil), animation, Create/AE2/GregTech addons, and pack tools (KubeJS, ProbeJS, packwiz). Use when starting a mod, adding a system, or asking which library to use."
---

# Choosing libraries for a mod or pack

The user's request decides the pick. Answer with **one recommendation plus the other options**, each with its cost. Library facts live in [`CATALOGUE.md`](CATALOGUE.md), grouped by need, with a checked date and a source on every fact. [`scripts/lib_facts.py`](scripts/lib_facts.py) refreshes them live.

## Steps

1. **Pin the facts** the choice turns on:
   - loader(s) and Minecraft version(s) (`mc-intake` if unknown);
   - one loader or multiloader;
   - what the mod adds, as a list of **needs** (blocks/items, mobs, config, screens, transfer, multiblocks, rendering, worldgen, docs, integration with mod X);
   - whether it extends another mod;
   - whether it's a mod (Java) or a pack (scripts and configs).

   Take what the request already says. Ask only for facts that change the pick. Done when every need has a loader and version to check against.
2. **Place it on a scope tier.** The tier sets how much dependency weight is fair:

   | Tier | Scope | Default |
   |---|---|---|
   | 0 | Content: blocks, items, mobs, recipes, a simple menu | The loader's own API (Fabric API, NeoForge/Forge) + data generation + mixins with MixinExtras. **No extra libraries** |
   | 1 | One solved problem inside a content mod: a config screen, an animated entity, accessory slots, recipe viewer support | One library per need, the most widely installed one that covers every target. A *compile*-only API for optional integrations |
   | 2 | Systems: machines with item/fluid/energy transfer, multiblocks, rich GUIs, many moving renders, custom AI | Settle the loaders first (frameworks like LDLib2 are NeoForge-only), then a stack: the loader's transfer API, a UI library, Flywheel or Veil for rendering |
   | 3 | An add-on to a host such as [Create](https://github.com/Creators-of-Create/Create), AE2, GregTech Modern or Mekanism | Inspect the host jar and matching API before choosing the starter. Verify compile dependencies separately from embedded runtime libraries. Declare the host as required. |
   | P | A modpack: recipes, custom machines, unification, distribution | No Java: KubeJS (+ ProbeJS typings) or CraftTweaker, Custom Machinery / MBD2, Almost Unified; packwiz to ship |

   Done when the tier is named with the need that put it there. A mod with several needs takes the highest tier among them.
3. **List the candidates per need** from `CATALOGUE.md`. Start with "Built in" and go up only when the built-in route costs more than a library would. Drop any candidate that lacks a build for every target loader and version. A target missing on Modrinth may exist on CurseForge or Maven, so check before dropping. Done when each need has its candidates with targets marked.
4. **Refresh the facts you'll state.** For every candidate you recommend or list, run it for the user's exact targets:

   ```
   python scripts/lib_facts.py modrinth <slug> --loader <loader> --mc <version>   # newest build + required/optional deps
   python scripts/lib_facts.py matrix <slug> [<slug> …]                           # all focus targets at once
   python scripts/lib_facts.py maven <repo-url> <group>:<artifact>                # code-only libraries
   python scripts/lib_facts.py github <owner>/<repo>                              # licence, archived, last push
   ```

   Done when each stated version, licence and dependency comes from a run made today, or is labelled with the catalogue's date. Correct the catalogue row (and its date) if the run differs.
5. **Weigh** each candidate on these points:
   - **target coverage:** every loader and version, now and for planned ports;
   - **dependency weight:** what players must install, and whether you can bundle it;
   - **licence:** custom and All-Rights-Reserved licences block bundling and forking (`mc-licence-check`);
   - **maintenance:** last update, archived, a version line that stops before the user's target;
   - **transitive requirements:** Multiblocked2 on 1.21.1 pulls in KilaGraph; GTM 1.21.1 pulls in LDLib and Configuration;
   - **what the user's pack or players already run:** a library they already have costs nothing extra.
6. **Answer** in this shape:
   - **Recommended:** the library or stack, tied to the user's words ("you said X and Y, so …"), with tier and targets.
   - **Options:** a table (option | fits because | cost: deps, licence, targets | checked on), including "write it yourself" where the scope allows.
   - **Next step:** the Gradle dependency lines or the template to start from, taken from the library's own docs or Maven, not from memory.

## Rules

- Tier 0 and 1 work stays on the loader API unless a need names a library. A dependency is something every player installs and every port must wait for.
- An **optional** integration (recipe viewers, Jade, Curios, AE2) uses a compile-only API dependency and loads its hook only when the other mod is present. A required add-on needs its host at runtime; test both the working pair and the loader's missing-dependency message.
- Check what a slug points at: some Modrinth slugs belong to unrelated projects (the catalogue's "Name traps").
- When a fact can't be refreshed (no network, rate limit), give the catalogue's date and source next to it.
