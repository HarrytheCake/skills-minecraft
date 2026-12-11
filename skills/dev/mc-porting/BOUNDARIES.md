# Version and loader boundaries

What changes when a port crosses a line. Items marked **(checked)** were confirmed in the author's own multiloader builds (Fabric + NeoForge, 1.20.4 / 1.21.1 / 1.21.11 / 26.1.2); items marked *(unchecked)* are well known but not yet confirmed in a build here: confirm, then mark them checked.

Library versions (Fabric API, Mod Menu, NeoForge, MixinExtras) are not listed: read them from the project's version files or the loaders' meta APIs.

## Java

| Minecraft | Java | |
|---|---|---|
| 1.18 – 1.20.4 | 17 | (checked: 1.20.4) |
| 1.20.5 – 1.21.x | 21 | (checked: 1.21.1, 1.21.11) |
| 26.1+ | 25 | (checked: 26.1.2) |

Gradle itself may need a newer JDK than the game (Loom 1.19 / Gradle 9.8 run on JDK 25 while compiling for 17 via toolchains) (checked).

## Mappings and obfuscation

- 1.20.4 – 1.21.x are obfuscated: Fabric's Loom remaps the jar at build time; mixin targets are remapped inside the classes (checked).
- 26.1+ ships unobfuscated: no remapping anywhere, Fabric's runtime names are Mojang's (checked: 26.1.2).
- NeoForge runs on Mojang's names since 20.2 (checked: 20.4, 21.1).
- Forge 1.20.1 develops on Mojang's names and runs on SRG names at runtime *(unchecked here)*.

## Loader metadata

- Fabric `depends.minecraft`: use the **exact** version (`"1.21.1"`). `"~1.21.1"` means "up to 1.22", so a 1.21.1 jar loaded on 1.21.11 and crashed in a mixin (checked).
- NeoForge 1.20.4 reads `META-INF/mods.toml`; 1.20.5+ reads `META-INF/neoforge.mods.toml` (checked: 1.20.4, 1.21.1).
- NeoForge client-only mod: `@Mod(value = ID, dist = Dist.CLIENT)` on 1.21+; on 1.20.4 check `FMLEnvironment.dist` (checked).
- NeoForge config screen: 1.20.4 `ConfigScreenHandler.ConfigScreenFactory`; 1.21+ `IConfigScreenFactory` extension point (checked).

## Game code

- **1.20.5:** item NBT becomes **data components** (`DataComponents`, `ItemStack.get/set`); custom NBT on items moves to `CUSTOM_DATA` *(unchecked here)*.
- **1.21:** enchantments become data-driven registry entries *(unchecked here)*.
- **1.21.4:** item models move to item model definitions (`assets/<ns>/items/<id>.json`); `custom_model_data` becomes a structured component *(unchecked here)*.
- GUI rendering, `GuiGraphics` and HUD layering changed several times across 1.20.5 – 1.21.x: diff the vanilla class you hook into between source and target before porting a screen or HUD mixin *(general advice)*.

## Adding to this file

One line per boundary, with what breaks, what to do, and (checked: <version>) once it was seen in a real build. Remove a line when no supported target crosses it any more.
