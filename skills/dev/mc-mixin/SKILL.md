---
name: mc-mixin
description: "Write, review or fix Minecraft mixins: choosing the injector, MixinExtras, accessors, access wideners and transformers, mixing into another mod. Use when a mixin fails to apply or two mods' mixins clash."
---

# Mixins

Which tool to reach for first, the habits that keep a mod compatible, and a checker. How an annotation works is in the official docs; look up the ones you're unsure of, in the version that matches the project (the sites open on their newest):

- [Mixin wiki](https://github.com/SpongePowered/Mixin/wiki), [mixin-cheatsheet](https://github.com/2xsaiko/mixin-cheatsheet), [MixinExtras wiki](https://github.com/LlamaLad7/MixinExtras/wiki)
- Fabric: [mixins](https://docs.fabricmc.net/develop/mixins/accessors), [access widening](https://docs.fabricmc.net/develop/class-tweakers/access-widening)
- Access transformers: [NeoForge](https://docs.neoforged.net/docs/advanced/accesstransformers), [Forge](https://docs.minecraftforge.net/en/latest/advanced/accesstransformers/). Mixin configs are listed in `[[mixins]]` of the mods.toml (Forge: `MixinConfigs` in the jar manifest).

MixinExtras ships with Fabric Loader 0.15+ and NeoForge 20.2.84+. Forge needs it bundled, as its README shows.

## Steps

1. **Look for an API first:** a loader event, callback, registry or data-driven hook (`mc-library-choice`). A mixin is for what no API reaches. Done when the reason for the mixin is written down.
2. **Pick the lightest tool that does the job**, in this order:
   - **Accessor / Invoker** for something private; an access widener or transformer when many members or a class need opening.
   - **`@Inject`** to run extra code, `cancellable` only when cancelling.
   - **MixinExtras** to change one value or call: `@ModifyExpressionValue`, `@ModifyReturnValue`, `@WrapOperation` (several mods' wraps chain), `@WrapWithCondition` (skip a call), `@WrapMethod`; `@Local` instead of capturing all locals.
   - **`@ModifyVariable` / `@ModifyArg`** when that's exactly the need.
   - **`@Redirect` and `@Overwrite` as a last resort**, with the reason in a comment: only one mod can redirect a call, and an overwrite breaks every other mixin into that method.
3. **Aim precisely** at a call (`INVOKE`) or field access. Add `ordinal` or a `slice` only when the target occurs more than once.
4. **Make failure loud:** `"required": true`, `"injectors": {"defaultRequire": 1}` and a `compatibilityLevel` matching the mod's Java. Prefix added members with the mod ID (`modid$name`) or use `@Unique`.
5. **Into another mod:** `@Pseudo` plus `targets = "their.Class"` as a string, `remap = false` for non-Minecraft names, the mod declared optional (`mc-mod-compat`). Their next update can move the target, so here use `require = 0`, commented, and let the feature degrade.
6. **Sides:** mixins into `net.minecraft.client` classes go in the config's `"client"` list (`mc-sides`).
7. **Check:** run `python scripts/mixin_check.py <source folder | built jar>`, then launch once with the target mods present, on a dedicated server if the target is common code and in a client if it isn't (`mc-dev-client-test`). Mixins fail only at load time, so a green build proves nothing.

   Done = no ERR, every WARN in your own mod fixed or commented, and the mixin's effect seen in the running game.

## When a mixin fails or clashes

- **The log names it:** `Mixin apply failed`, `InvalidInjectionException` (with the target and the count it found), `@Shadow field … not located`, "Critical injection failure". More patterns: `mc-crash-diagnosis`.
- **Two mods in one method:** run `mixin_check.py` on both jars. An `@Overwrite` or `@Redirect` in one is usually the clash; on your side use `@WrapOperation` or another injection point.
- **To see what was applied:** `-Dmixin.debug.export=true` writes the merged classes to `.mixin.out/` in the run folder. Decompile only your own mods or ones whose licence allows it (`mc-licence-check`).
