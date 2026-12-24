---
name: mc-gui-design
description: "Design Minecraft mod screens, menus and HUD overlays that read well at every GUI scale and language: layout on the scaled grid, vanilla-consistent panels and sprites, container slots, text that fits translations, HUD placement. Use when designing, reviewing or fixing a mod's screen, config menu or HUD."
metadata:
  status: beta
---

# Designing mod screens and HUDs

**Beta:** a first draft. Its rules come from vanilla's own GUI files and from real mod UI work, but it hasn't been used across many projects yet. Expect changes.

Measurements and vanilla facts are in [`REFERENCE.md`](REFERENCE.md). Pick the UI library with `mc-library-choice`. Draw the textures with `minecraft-style-art`, and check their files with `mc-resource-pack`. For a mod-specific screen, start from that look's style file in `minecraft-style-art` (`styles/`) if one exists, then compare the mod's GUI sprites and screenshots if its art licence and AI policy allow it (`mc-inspect`, *Check the art rights first*); otherwise ask the user to describe or approve examples. Draw your own sprites. Use `mc-inspect` style inspection on relevant sprites when available. Identify how a slot differs from a button and how active states stand out. A machine casing alone tells you little about the mod's panels.

## Steps

1. **List what the screen is for.** Write down:
   - the player's task in one line;
   - every piece of information shown, and every action;
   - which of them are used every time, and which rarely.

   Rare items go behind a tab, a button or a tooltip. Done when each item has a place: always visible, on demand, or cut.
2. **Pick the kind of screen.** It decides where the logic lives:
   - **Container menu:** the server owns inventory slots or machine state. A menu class on both sides, a screen on the client. Never trust the client's numbers.
   - **Client screen:** config, info, a book. Client only.
   - **HUD overlay:** no input; it must share the screen with vanilla's HUD.

   Done when the kind is named and the data source for every value is known.
3. **Lay it out on the scaled grid.**
   - Work in GUI pixels, not window pixels. The smallest case is a 320×240 scaled screen (see REFERENCE).
   - Container panels follow vanilla's metrics: 176 wide, slots on an 18-pixel pitch, the title at (8, 6).
   - Anchor HUD elements to a screen edge or the centre, with an offset. Keep them clear of vanilla's hotbar, health, chat, boss bar, scoreboard and effects.

   Done when a sketch or mock-up shows every element at the smallest scaled size with nothing overlapping.
4. **Style.** Choose one look:
   - **vanilla-consistent** (the default): the vanilla panel palette, nine-slice sprites, the vanilla font;
   - **themed:** your own sprites, used consistently, with contrast at least as clear as vanilla's.

   Show state with more than colour: icon, text or shape as well. Done when every state (hover, focused, disabled, selected, error) has a look.
5. **Build:**
   - Draw backgrounds and buttons as GUI sprites with nine-slice scaling (1.20.2+), so they resize without stretching the borders.
   - Measure text with the font's width function. Never assume a width.
   - Make every control reachable with Tab and Enter, and give it narration text.
6. **Check at the edges** with `mc-dev-client-test` screenshots:
   - GUI scale 1, 2, 3, 4 and Auto, at a small window (854×480) and a large one;
   - with `en_us`, a long language (`de_de`) and a CJK language (`zh_cn`);
   - for a HUD: with the debug screen, chat, a boss bar and effects showing.

   Done = no overlap, no text cut or spilling out of its box, everything reachable, at every combination tried. List the ones not tried.

## Rules

- **Small CJK text needs GUI scale 2 or more.** Chinese and Japanese glyphs at scale 1 lose strokes. Make sure text-heavy screens work at scale 2, or offer a bigger text option.
- Text grows in translation (German often by a third). Give labels room, wrap long text, and use a tooltip rather than truncating silently.
- A HUD element can be moved or hidden in the config, hides with F1, and draws nothing when it has nothing to show.
- Touch only your own screen or element. Changing a vanilla or other mod's screen goes through a documented hook or a narrow mixin, and leaves everything you didn't mean to change alone.
- Draw cheaply: no new objects or text layout every frame for content that didn't change. Cache it.
