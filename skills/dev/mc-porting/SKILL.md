---
name: mc-porting
description: Port a Minecraft mod to another Minecraft version or loader (Fabric, NeoForge, Forge), including Yarn-to-Mojang mappings and multiloader layouts. Use when porting, adding a version or loader target, or when code breaks across Minecraft versions.
---

# Porting a mod across versions and loaders

## Steps

1. **Facts first.** Source and target: Minecraft version, loader + version, mappings, Java (`mc-intake` if unknown). Read [`BOUNDARIES.md`](BOUNDARIES.md) for every boundary between source and target; list the ones crossed before editing.
2. **Mappings before logic.** A Yarn-named Fabric mod going to NeoForge or a multiloader layout moves to Mojang names first: Loom's `migrateMappings --mappings "net.minecraft:mappings:<mc>"` remaps Java code into `remappedSrc/`; names inside strings (mixin `method =` / `target =`, `@Accessor`/`@Invoker` values, descriptors) are not remapped and need a pass of their own. With local same-version Tiny v2 mappings, [scan Java mixin strings](MIXIN-STRINGS.md) for candidates and ambiguous selectors. Review owners, overloads and `remap=false` by hand. Done = no Yarn name left in source or strings, every selector checked against its intended target, and the old version still builds.
3. **Split by what it touches** when going multiloader: plain logic with no Minecraft imports (`core`, unit-testable), Minecraft code for both loaders (`common`, Mojang names, mixins), and loader glue (entrypoints, events, config screens, metadata) per loader. Loader specifics reach shared code through a small service interface (`ServiceLoader`), never through `if (loader == …)` in shared code.
4. **Port one target at a time:** copy the closest working target, build, fix compile errors against the boundary list, then run it (`mc-dev-client-test`). The build compiling is not done: mixins fail only at load time.
5. **Metadata per target:** dependency ranges, Java version, mixin config `compatibilityLevel`, resource/data pack format (look the number up for the target version; don't carry the old one over).
6. **Report** per target: built / unit tests / ran in game, and which boundaries were crossed. A target that was only built is reported as such.

## Rules

- Keep the oldest supported target building while porting; a port that breaks the source version isn't finished.
- Third-party mods the code hooks into must exist for the target version with the same API; check before porting that code, and make the hook optional if it doesn't.
