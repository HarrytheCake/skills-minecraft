# Match an instance to its game folder

Ask the user to confirm the launcher's selected instance and open its game folder. Record the game version, loader, Java override or default, and whether other instances share that folder. A launcher installation path alone doesn't identify a game folder. Use only the fields needed; keep account files, tokens, full profiles, command lines and logs private.

## Prism Launcher and the MultiMC family

- Check the launcher's configured instances folder first. Look for `instances/<instance>/` under the launcher data root, including portable folders on other drives. For Prism, candidate roots include `%APPDATA%/PrismLauncher`, `~/Library/Application Support/PrismLauncher` and `${XDG_DATA_HOME:-~/.local/share}/PrismLauncher`. A custom instance list may be elsewhere.
- `mmc-pack.json` → `components`: `net.minecraft` gives the game version; read the selected loader component's `uid` and `version`, not the instance name. Check Java in the instance settings (`instance.cfg`: `OverrideJavaLocation`, `JavaPath`) and inherited launcher settings. A configured override isn't proof of the runtime used.
- Use `.minecraft/` or `minecraft/` inside the instance. If both exist, confirm the active one in the launcher. Prism may keep metadata for managed jars in `mods/.index/*.pw.toml`; compare with enabled files and loaded versions. The shared vanilla client is normally under the launcher root at `libraries/com/mojang/minecraft/<v>/minecraft-<v>-client.jar`.
- Portable Windows Prism layout observed. Installed defaults, MultiMC variants and Java override keys are *(unchecked)* here.

## Official Minecraft Launcher (Java Edition)

- Start with Installations → the chosen installation → Edit. Check the selected version, Game Directory and Java executable override (otherwise the launcher chooses Java). A blank game directory normally uses the launcher data root: `%APPDATA%/.minecraft`, `~/Library/Application Support/minecraft` or `~/.minecraft`. A custom directory changes the game folder, not the location of the shared `versions/` tree.
- `launcher_profiles.json` can describe multiple installations (`profiles` → `gameDir`, `lastVersionId`, `javaDir`). Confirm these values in the UI instead of reading or copying the file. Never choose by display name, most recent launch or the first matching folder. Resolve rolling selections such as latest release to an exact installed version before inspection.
- Check `versions/<id>/<id>.json` under the launcher root. Follow `inheritsFrom` to the base game; loader libraries belong to the selected version chain. The vanilla client is `versions/<base>/<base>.jar`, not a loader jar. Missing parents, conflicts or custom metadata require confirmation. Without separate managed mod metadata, inspect enabled jars in the chosen game's `mods/` (may be absent on vanilla).
- Windows launcher root, profile filename and `versions/` directory observed. Profile fields, UI, other platforms and inherited client layouts are *(unchecked)* on a live installation.

For either family use the confirmed game folder's `logs/latest.log` for actual loaded versions only when authorized. Other launchers: ask for the confirmed game folder and version details; don't assume either layout.
