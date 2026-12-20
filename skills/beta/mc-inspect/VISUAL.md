# Visual inspection for a pixel redraw

**Subject** tells you what to keep. **Style** tells you how other artists handled similar problems. Use the available branch or both. If the reference is missing, ask for a local PNG or identify what you're inferring from the brief.

Use original or authorized references. Check the source's licence and AI-use terms before processing. If the intended use is restricted or unclear, record the source and limitation only. The script runs locally, but opening its study in a hosted agent can send reference pixels off the machine. Confirm permission for that transfer separately; local inspection never grants redistribution rights.

Run [inspect_visual.py](scripts/inspect_visual.py) from this skill with Python 3.9+. Each `--out` must be a new private scratch folder outside assets. Supply single-frame PNGs up to 16 MiB each; export animation frames or keyed transparency as RGBA first. For each command, read `report.md` for the panel key **and open `study.png`**. If you can't see images, ask for a visual review and mark the decisions below unverified.

## Subject: supplied concept, illustration or sketch

```sh
python -I scripts/inspect_visual.py subject concept.png --target 16 --out studies/subject
```

1. **Read the shape.** Use a concept up to 1536 px per side, framed as intended. The full canvas including margins fits the square target. Compare the original to the silhouette and contrast lines. Identify the axis, relative sizes and gaps that distinguish it from a plausible misreading. Alpha shows coverage, not meaning: a line drawing gives strokes, shadows count too, and opaque paper needs judgement by eye or a cutout.
2. **Choose landmarks.** Compare the colour groups to the target panels, especially the tiny pair at 100% zoom. Where does a line disappear or a hole close? Name the cues to keep, exaggerate or sacrifice and why. For example, a wrench can lose a bolt head more easily than the open bite between its jaws. The averaged view tests loss of detail; design a fresh shape on the grid.

## Style: selected pixel references or a draft comparison

```sh
python -I scripts/inspect_visual.py style tool.png buckle.png --out studies/style
```

1. **Choose peers.** Supply 1–4 PNGs up to 256 px per side. Prefer similar scale, material and job. For a pack, use the [texture measurements and contact sheets](SKILL.md#style-textures-and-multiblocks) to locate peers by sheet position and file name. Read the individual source PNGs from the matching local assets or take just those entries from the named jar into scratch. A checkerboard baked into a sheet loses alpha. Keep input order for the row key.
2. **Trace a construction choice.** Follow one feature across colour, light/dark, cluster seams and exposed rim. Where are steps joined into a mass? Where does a glint replace a dark outline? On an opaque circuit board, compare the spaces between traces and the way components interrupt them. Swatches are sorted by brightness, not assigned to materials. Identify the actual neighbours on the image.
3. **Separate style from subject.** Cite a row and location for the treatment you want to try. Compare another peer when available; note where they differ. Use a folder median or style file as context, not a target score.

## Critique the redraw

Run `style` again with a peer and the draft in a new folder. Look at the draft at actual size first: what does it read as, and what else could it be? Check each chosen landmark against the subject and each material against its peer. Fix specific misses (for example, reopen a notch before polishing highlights), then reopen the revised draft at both scales. Finish with what changed or why the draft already works, and any unresolved visual question. This inspection complements the art skill's technical check and tiling preview.
