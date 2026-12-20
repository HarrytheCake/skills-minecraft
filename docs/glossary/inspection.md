# Inspection and style

Reading other people's mods and packs, read-only, to get the facts and the look a piece of work must fit: a host's API, a pack's IDs and quests, a mod's art style.

## Language

### Hosts

**Host**:
The other mod an add-on extends and requires (Create, for example); its actual jar decides the loader, game version and API.
_Avoid_: Parent mod, base mod, dependency (alone)

**Add-on**:
A mod that requires a host and is built against that host's inspected jar.
_Avoid_: Addon mod, extension, plugin

**Optional integration**:
Support for another mod that works when it is present and is not required to run.
_Avoid_: Soft dependency (unless quoting a loader), compat (alone)

**Supported API**:
The host's declarations meant for add-ons, as opposed to internal classes that compile but may change without notice.
_Avoid_: Public classes (public Java visibility is not support)

### Packs

**Launcher**:
The program that installs and starts Minecraft for the player (Prism Launcher, the official launcher, the CurseForge app, …); each keeps its instances in its own layout.
_Avoid_: Client (that is the game), installer

**Instance**:
One launcher's self-contained setup: a game folder plus the launcher's record of game version, loader and Java.
_Avoid_: Profile (the official launcher's word for it; say "instance" and name the launcher), pack

**Game folder**:
The folder the game runs in, holding mods, config, saves and logs (`.minecraft` for the official launcher).
_Avoid_: Minecraft folder, install dir

**Inspection report**:
The inspector's read of one instance (mods, IDs, tags, recipes, quests), queried rather than read whole.
_Avoid_: Dump, export (that is KubeJS's), index

**Fresh / stale**:
Whether an inspection report still matches the detected game and loader versions and the inputs it read. A fresh report can still have a runtime gap.
_Avoid_: Valid, outdated

**Runtime gap**:
Items and recipes that exist only in the running game (GregTech materials, KubeJS changes) and so are missing from what jars show.
_Avoid_: Missing data, bug

**Quest book**:
A pack's quest files, edited by hand, in game and by scripts; never overwritten, only merged.
_Avoid_: Quest data, chapters (alone)

### Style

**Flat candidate**:
An item reference whose metadata leads to one apparent layer on a generated item template. The texture entry exists; its pixels, runtime tint, final rendering and permission to use it are unknown.
_Avoid_: Verified icon, rendered item

**Item peer**:
An example chosen for what it shows about the subject or the target inventory. It can illustrate a cue to use or a mismatch to avoid, depending on that role.
_Avoid_: Template (a peer isn't a starting texture)

**Palette grid**:
A sprite written as a palette of one-character codes plus one text row per pixel row (`.` = transparent), which `draw_grid.py` checks and renders. Optional ramps say which codes are steps of one colour.
_Avoid_: Pixel map, ASCII art, template

**Colour ramp**:
The steps of one colour from dark to light (shadow, mid-tone, highlight) in a texture's palette; straight (value only) or hue-shifted.
_Avoid_: Gradient (implies smooth blending), shade set

**Stray pixel**:
A lone pixel whose colour belongs to none of the neighbouring ramps, or a pixel detached from the silhouette (touching it at a corner counts as attached). A lone lighter or darker step of a neighbour's ramp, like a glint, is not a stray. Exact when ramps are named; otherwise estimated from hue.
_Avoid_: Noise (that is a whole-texture pattern), orphan pixel

**Style file**:
A written look of one mod family (GregTech, Mekanism, AE2, Create, generic tech, magic) that overrides named vanilla art rules.
_Avoid_: Theme, preset, texture pack

**Vanilla baseline**:
The same measurements taken on Minecraft's own textures, which every style is compared against.
_Avoid_: Default style, reference pack

**Measurement**:
Numbers a script takes from real textures or multiblocks (palette, outline, light, noise, size); no textures are copied.
_Avoid_: Analysis, scan

**Contact sheet**:
A grid of one folder's textures on a checkerboard, shown beside the numbers.
_Avoid_: Preview, atlas, thumbnail

**Style inspection**:
A visual study of how selected pixel references construct a look (clusters, edges, lighting and palette), with the artist judging what to apply to a redraw.
_Avoid_: Style score, palette matching

**Subject inspection**:
A visual study of what makes a concept recognisable (shape, gaps, colour masses and landmarks) and what may disappear at the target size. The artist chooses what to preserve.
_Avoid_: Automatic sprite conversion, object recognition

**Outside-agent job**:
A scrubbed brief, read-only run and checked report by a second agent that describes what the measurements show; its rules count only after the main agent's review.
_Avoid_: Subagent (that is the main agent's own helper), delegation

**Scrubbed brief**:
A job's inputs after paths, e-mails, UUIDs and account names are refused or made relative; the only thing that leaves the machine.
_Avoid_: Sanitised prompt, redacted input
