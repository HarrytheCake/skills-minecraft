---
name: mc-mixin
description: "Write or review Minecraft mixins so they apply, fail loudly, and leave room for other mods: picking the injector (Inject, MixinExtras WrapOperation and friends, accessors), mixing into another mod, access wideners and access transformers, side-correct mixin configs. Use when adding or changing a mixin, when one fails to apply, or when two mods' mixins clash."
---

# Mixins

**The official docs are the source** for how each annotation works. This skill holds what they don't: which tool to reach for first, the habits that keep a mod compatible, and a checker. Read the page for the exact annotation before writing it, in the docs version that matches the project's Minecraft version. The docs sites default to their newest version.

| What | Where |
|---|---|
| Mixin itself (injectors, `@At`, configs) | [SpongePowered Mixin wiki](https://github.com/SpongePowered/Mixin/wiki); quick lookup: [mixin-cheatsheet](https://github.com/2xsaiko/mixin-cheatsheet) |
| MixinExtras (`@WrapOperation`, `@ModifyExpressionValue`, `@Local`, …) | [MixinExtras wiki](https://github.com/LlamaLad7/MixinExtras/wiki) |
| Fabric | [docs.fabricmc.net: Mixins](https://docs.fabricmc.net/develop/mixins/accessors), [access widening](https://docs.fabricmc.net/develop/class-tweakers/access-widening), [Fabric wiki: mixin tutorials](https://wiki.fabricmc.net/tutorial:mixin_introduction) |
| NeoForge / Forge | [NeoForge: access transformers](https://docs.neoforged.net/docs/advanced/accesstransformers), [Forge: access transformers](https://docs.minecraftforge.net/en/latest/advanced/accesstransformers/); mixin configs are listed in `[[mixins]]` of the mods.toml (Forge: `MixinConfigs` in the jar manifest) |
| Writing them with IDE help | [Minecraft Development plugin for IntelliJ](https://mcdev.io/): target and descriptor completion, error highlighting |

MixinExtras ships with Fabric Loader 0.15+ and NeoForge 20.2.84+. Forge needs it bundled, as its README shows.

## Steps

1. **Look for an API first.** Use a loader event, callback, registry or data-driven hook if one exists for the change (the loader docs, then the library list in `mc-library-choice`). A mixin is for what no API reaches. Done when the API search is written down, or the mixin's reason is.
2. **Pick the lightest tool that does the job**, in this order:
   - **Accessor / Invoker** to read or call something private. An access widener / transformer when many members or a class need opening.
   - **`@Inject`** at HEAD/RETURN/an invoke to run extra code, with `cancellable` only when cancelling.
   - **MixinExtras** to change one value or call: `@ModifyExpressionValue`, `@ModifyReturnValue`, `@WrapOperation` (wraps a call, and several mods' wraps chain), `@WrapWithCondition` (skip a call), `@WrapMethod`. Use `@Local` instead of capturing all locals.
   - **`@ModifyVariable` / `@ModifyArg`** when that's exactly the need.
   - **`@Redirect` and `@Overwrite` only as a last resort**, with the reason in a comment. Only one mod can redirect a given call, and an overwrite breaks every other mod's mixin into that method.
3. **Aim precisely.** Pick a target that survives updates: a method call (`INVOKE`) or a field access, not an ordinal in a long method. Add `ordinal` or a `slice` only when the target occurs more than once.
4. **Make failure loud:**
   - In the config: `"required": true`, `"injectors": {"defaultRequire": 1}`, and a `compatibilityLevel` that matches the mod's Java.
   - `require = 0` only on a mixin into an optional or another mod (with `@Pseudo`), commented.
   - Prefix every added member with the mod ID (`modid$name`), or use `@Unique`.
5. **Into another mod:**
   - Use `@Pseudo` plus `targets = "their.Class"` (string, not class literal), and `remap = false` for non-Minecraft names.
   - Declare the mod as optional (see `mc-mod-compat`).
   - Expect their next update to move the target, so use `require = 0` and make the feature degrade.
6. **Sides:** put mixins targeting `net.minecraft.client` classes in the config's `"client"` list, never in `"mixins"` (see `mc-sides`).
7. **Check:**
   - Run `python scripts/mixin_check.py <source folder | built jar>`. It reports configs (`required`, `defaultRequire`, `compatibilityLevel`, listed classes that don't exist, JSON that only Mixin's lenient parser accepts), client targets in the common list, and every `@Overwrite`, `@Redirect`, `@ModifyArgs` and `require = 0` outside `@Pseudo`.
   - Then launch with the target mods present (`mc-dev-client-test`). Mixins fail only at load time, so a green build proves nothing.

   Done = no ERR, every WARN in your own mod fixed or commented, and the game loaded with the mixin applied (its effect seen, or `-Dmixin.debug.export=true` output checked).

## When a mixin fails or clashes

- **The log names it:** look for `Mixin apply failed`, `InvalidInjectionException` (with the injector's target and the count it found), `@Shadow field … not located`, or a "Critical injection failure". `mc-crash-diagnosis` has the patterns.
- **Two mods in one method:** run `mixin_check.py` on both jars, which lists their `@Redirect`/`@Overwrite`. An `@Overwrite` or `@Redirect` in one of them is usually the clash. The fix on your side is a `@WrapOperation` or an injection at a different point.
- **To see what was applied:** `-Dmixin.debug.export=true` writes the transformed classes to `.mixin.out/` in the run folder. Decompile those to read the merged result. Only for your own mods, or mods whose licence allows it (`mc-licence-check`).
