---
name: mc-translation
description: "Make a Minecraft mod or resource pack translatable and keep its translations working: lang keys and their naming, Component.translatable arguments, fallback to en_us, layouts that fit long and CJK text, translators and their credit, checking every language file. Use when adding player-visible text, adding or updating a language, or when text shows as a raw key, shows %s, or is missing in one language."
---

# Translations

**The official docs are the source** for the API: [Fabric: text and translations](https://docs.fabricmc.net/develop/text-and-translations), [NeoForge: I18n](https://docs.neoforged.net/docs/resources/client/i18n). For generating `en_us.json` from code, see `mc-datagen`. This skill holds the rules the docs leave out, and [`scripts/lang_check.py`](scripts/lang_check.py).

**How the game reads them** (checked in the 26.1.2 code):
- It loads `en_us` first, then lays the chosen language over it, so a missing key shows English and a key missing from `en_us` too shows the raw key.
- Lang files are lenient JSON (comments and trailing commas pass; a missing comma drops the whole file). Inside a jar, only lowercase file names are found.
- `.json` since 1.13; `.lang` before.

## Steps

1. **Every player-visible string goes through a key:**
   - `Component.translatable(key, args…)` (Yarn: `Text.translatable`).
   - Never build a sentence by joining translated pieces, because other languages need a different word order. Use one key with arguments.
   - Plurals have no built-in support, so use separate keys (`…one`, `…other`) chosen in code.
2. **Name keys like vanilla, with the mod ID:**
   - Content keys: `item.<modid>.<name>`, `block.…`, `entity.…`, `effect.…`, `enchantment.…`, `biome.…`, `itemGroup.<modid>.<name>`, `death.attack.<modid>.<type>`, `subtitles.<modid>.<event>`.
   - Your own UI keys: `<modid>.<area>.<name>`.
   - Keybinds: `key.<modid>.<action>`. The category is `key.categories.<modid>` before 1.21.9; from 1.21.9 categories are registered IDs with keys `key.category.<namespace>.<path>` (checked: absent in 1.21.4's lang file, present in 1.21.10 and 26.1.2).
   - Item tag names for recipe viewers: `tag.item.<namespace>.<path>`.
   - Mod lists: Mod Menu reads `modmenu.nameTranslation.<modid>`, `modmenu.descriptionTranslation.<modid>` and `modmenu.summaryTranslation.<modid>`. NeoForge's mod list reads `fml.menu.mods.info.description.<modid>`.
   - NeoForge's built-in config screen: `<modid>.configuration.<option>` (+ `.tooltip`).
   - (The last three were seen across published 1.20.4/1.21.1 mods; check the docs for your version.)

   Done when every new key follows one pattern and the agent file names it.
3. **Arguments:**
   - `Component.translatable` supports only `%s`, `%1$s` (positional, so translators can reorder) and `%%`.
   - Any other conversion (`%d`, `%.1f`) makes it show the whole line raw with no values. Format numbers in code first, then pass them as `%s`.
   - `I18n.get` / `String.format` take any conversion, but don't mix the two styles for one key.
4. **Layout that survives other languages:**
   - Measure text with the font (`font.width`) and wrap it, never fixed widths. German and Russian often run 30%+ longer than English.
   - CJK glyphs blur when scaled below normal text size, so don't shrink text to make it fit.
   - Tooltips and buttons get the longest language's text in a test (`mc-gui-design`).
5. **Server-only mods:** players' clients don't have the mod's lang files, so a key sent to a vanilla client shows raw. Send text the client can render: vanilla keys, literal text, or a server-side translation library *(unchecked: pick one per loader)*.
6. **Translators:**
   - Take contributions through pull requests or a translation platform (Crowdin, Weblate).
   - Note each language's contributors in the credits. Write down the licence that contributed strings fall under.
   - A machine translation is marked as one until a native speaker checks it.
   - Translating someone else's text (a server's or another mod's strings) needs their permission to publish (`mc-licence-check`).
7. **Check:**
   - Run `python scripts/lang_check.py <jar | resource pack | source folder> --src <source folder>`.
   - It reports: invalid files and capitals in names (ERR, the game drops them); duplicate keys; conversions `Component.translatable` can't show; arguments that differ from `en_us`; stale keys; keys the code uses that `en_us` lacks; per-language coverage.
   - Then look in game: switch to the longest language and to a CJK one (F3+T reloads resource packs), and read every changed screen.

   Done = no ERR, every WARN fixed or explained, and the screens read in two languages besides English.
