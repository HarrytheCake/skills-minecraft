---
name: mc-licence-check
description: Check licences and permissions before shipping, bundling, porting or borrowing someone else's mod, code, art, text or data in a mod or modpack. Use when adding a third-party mod to a pack, reusing code, porting another mod, or bundling art, translations or wiki content.
---

# Licences and permissions

## Steps

1. **Name the thing and how it travels:** a mod referenced by download link (Modrinth/CurseForge metafile), a jar bundled in a pack or jar (jar-in-jar, `include`), copied code, a port of a mod, art, translations, wiki text, a server's strings.
2. **Find its terms:** the `LICENSE` in its repo or jar, the licence field on its Modrinth/CurseForge page, any extra terms in its README (some custom licences forbid decompiling, competing features or redistribution). No licence found = all rights reserved: it needs the owner's written permission.
3. **Apply the terms:**
   - *Linked downloads* (modpack metafiles): allowed for nearly every mod; check the mod's page for modpack rules.
   - *Bundling or redistributing* a jar: only what the licence allows; keep its licence file next to it.
   - *Copying code:* MIT / Apache-2.0 / BSD: allowed with the copyright notice kept (Apache-2.0 also its NOTICE). LGPL: allowed as a separate library. **GPL:** the combined work becomes GPL; take ideas only and write the code fresh, unless the project is GPL itself.
   - *A port of another mod:* the original's licence binds the port; keep its notice and credit.
   - *Art, sounds, translations, wiki text:* CC BY / CC BY-SA allow it with credit (BY-SA: same licence for that content); anything else needs recorded permission.
   - *A server's content or rules* (e.g. a server that allows only approved client mods): follow the server's own rules on top of the licences.
4. **Record** in the project: a permission line (who, when, where, what it covers) for anything that needed permission; the credit in the shipping project's `NOTICE` / credits. Done = every item from step 1 has its licence named and its requirement met, or is marked "waiting for permission" and not shipped.

## Platform disclosures

Modrinth asks per project whether the mod interacts with external systems (network, other processes, opening a browser) and whether it contains AI-generated content; answer truthfully for each mod.
