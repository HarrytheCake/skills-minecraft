# From a concept image to a 16 × 16 item

Research snapshot. **All linked sources retrieved 2026-12-17.** Repository links pin the reviewed commits. Evidence below is from publication metadata, upstream documentation and static source review, not independent tests. No software installed or run, artwork processed, assets uploaded or outputs ranked.

**For a smooth 1024 × 1024 concept, try Pixagram's fixed-size downscaler first. For an enlarged sprite, recover the grid first.** Neither operation decides that the empty space between a wrench's jaws matters more than a highlight. At this reduction one output cell covers 64 × 64 source pixels. A missed opening can change the identity of the item even if the other 255 cells are good.

## Shortlist for an offline trial

1. **Plain area resize + palette mapping, then Pixagram on the same input.** Use a fixed palette, explicit 16 × 16 dimensions and binary alpha for cutouts. Compare the default `--contours 0.7` with `--contours 0` to test whether the setting affects a deliberate opening. A gap in an ink line and a deliberate opening need opposite treatment. [CLI][p-cli] · [algorithm][p]
2. **If internal lines disappear, test a separate contour layer.** Use Pixel-Art Converter's approach as a reference: find dark lines before final reduction, retain their coverage separately and restore selected marks from the palette after cleanup. Do not let ink extend into protected empty cells. [Pipeline][a-convert] · [line extraction][a-lines]
3. **Only for visible repeated blocks**, try Retro Diffusion's classical Pixel Art Fixer. Accept a recovered 16 × 16 grid only if the evidence fits. If it recovers 32 × 32, keep that result as a separate intermediate; shrinking it to 16 × 16 is another design decision. [Detection and reconstruction][r] · [API][r-api]

These are proposed experiments, not requirements for the [portable library](../AGENTS.md). Prefer an already installed, separately invoked local tool for a trial. For a built-in path, start with an original standard-library implementation of the small mask and colour operations below, not a Rust, scientific Python or browser runtime dependency. Follow the [toolkit budget](../SCOPE.md): cold download, installed size, caches and peak temporary space remain unknown for these builds. Upstream timings below are not comparable across tools.

## What the methods actually do

### Choose features and colours together

[Timothy Gerstner, Doug DeCarlo, Marc Alexa, Adam Finkelstein, Yotam Gingold and Andrew Nealen, *Pixelated Image Abstraction* (2012)][g] treat mapping features to pixels and choosing a reduced palette as a joint problem. [Their 2013 extension][gj] adds manual constraints during iteration. **Idea only:** allow the person supplying the concept to mark a few must-keep features rather than hoping the largest colour regions identify them. The project metadata does not establish an exact 16 × 16 interface, RGBA behaviour, dependencies or cost. The authors link source and desktop archives, but the pages do not establish redistribution terms. Article, figures, examples and archive contents are not cleared here; metadata only, no archive or paper extraction.

[Pixagram, *smart-downscaler* 1.0.1][p] is the most direct candidate for this trial. Its PAX path groups samples within each output cell into competing colours, discounts blends, scores features as well as area, then builds a global palette and refines assignments. It can also use a supplied palette. Its thin-line and contour controls address different problems from palette size. It may bridge a deliberate break; protecting a particular opening is not a documented guarantee. The authors note limitations on fine repeated patterns and colour drift when an initial resolution cap applies. The documented default cap of 1.6 MP exceeds this example's 1.05 MP.

- **16 × 16 explicitly exercised upstream:** the [release tests][p-test] include a 64 × 64 flat input reduced to 16 × 16. That is not a test of a wrench. The [CLI][p-cli] accepts both dimensions, a fixed palette, thin-feature and contour strengths, and alpha mode and threshold. Use `--use-palette swatches.png` for a fixed set of colours. `--colors 16` (alias `--palette 16`) sets a colour budget, not dimensions or specific swatches.
- **Alpha:** [sampling][p-alpha] weights by opacity and pads hidden RGB for structural analysis. Auto distinguishes hard edges with an antialias fringe from genuinely soft regions. Use binary mode for a cutout, preserve mode for intentional translucency. Neither is background removal. [Options][p]
- **Integration:** [Rust manifest][p-cargo] lists `ordered-float`, with `image` and Rayon in the default native build; WebAssembly adds binding dependencies. Prefer the local CLI to embedding a browser build. [Upstream performance table][p] reports best-of-several complete calls on a two-core x86-64 VM, 1024² to **64 wide**, 16 colours, balanced: 72 ms native, 131 ms WASM in Node 22. Not a 16² measurement or an installation estimate.

### Keep contrast or draw a contour?

[Weber, Waechter, Amend, Guthe and Goesele, *Rapid, Detail-Preserving Image Downscaling*][d] is a useful alternative to flat averaging. The [MATLAB reference][d-m] computes a neighbourhood reference from a coarse image and gives samples farther from that reference more weight, controlled by an exponent. Width and height are parameters, so 16² is inferred, not a verified example. This could retain a dark seam but could just as readily promote noise. It has no palette stage or explicit alpha handling in that path. **Use the idea as a small comparison, not a drop-in port:** the vertical overlap check compares against the starting coordinate while its correction uses the ending coordinate in both passes. Check symmetry on a flipped input before trusting that reference. The alternative [CUDA build][d-cmake] requires CUDA and OpenCV; [upstream][d] describes CMake 2.8, CUDA 6.0, OpenCV 3.x and a compatible GPU. Neither that stack nor MATLAB is a portable prerequisite. No relevant sprite timing established.

[AleksTomatoOnion, *Pixel-Art Converter*][a] instead stylises a working image. Its [pipeline][a-convert] separates a [difference-of-Gaussians dark-line mask][a-lines] before final downsampling, thresholds alpha, can remove a plain background before palette selection, and restores lines after quantisation and cleanup. [Alpha-weighted averaging][a-pixel] keeps hidden RGB out of edge colours. Fixed palettes and adaptive ramps serve different purposes: use a fixed palette for exact swatches; cool shadows and warm lights are a style choice. [Neighbour cleanup][a-clean] could remove an intentional single-pixel rivet. Keep isolated marks only where they carry information.

- **Size trap:** the [resolution slider][a-ui] starts at 24 pixels wide. The [settings importer][a-import] accepts 8–1024 and [target sizing][a-pixel] derives height from aspect ratio. A square input with imported width 16 and export scale 1× is therefore a plausible route, **not tested**. A 16× export multiplier enlarges the result.
- **Integration:** an offline browser app after setup, not a documented batch CLI. [Manifest][a-pkg]: React and React DOM, with TypeScript and Vite for building. The raw-pixel pipeline is a more useful reference than the UI. No verified runtime or installed size for this task. [README][a]

### Recover an existing lattice

[Astropulse / Retro Diffusion, *Pixel Art Fixer*][r] combines periodicity evidence such as autocorrelation and run lengths. Its two-stage reconstruction votes on quantised labels and recovers colour from source samples. **Voting labels are not a guaranteed final palette.** In the [Python reconstruction][r-recon], the two-stage alpha mask requires a strict majority of samples above 127. A thin prong occupying less than half a cell can vanish even when its colour is distinctive.

- **Normally inferred**, not a promise of 16². The [Python API][r-api] can bypass detection with `force_step`: 64 on 1024² implies 16² by rounding the dimensions divided by the step. The [Rust CLI][r-rust] also accepts explicit reconstruction steps and counts. Forcing a grid is not evidence that the input had one.
- **Offline classical implementations:** [Python 3.9+ manifest][r-py] requires NumPy, SciPy, OpenCV and Pillow; [Rust manifest][r-cargo] includes `image`, Rayon, RustFFT and Serde. A standalone executable still has build dependencies. [Upstream fast-mode comparison][r-rust] on a 5800X, fresh process, one 1.6 MP case: Rust 0.83 s / 166 MB peak RSS versus Python 11.6 s / 356 MB. Neither figure is disk size or a 16² result. The [separate hosted neural service][r] is excluded: no inference, training-data or model rights inferred from the classical code.

## Reuse boundary

- **MIT code candidates:** [Pixagram © 2026][p-license], [Astropulse, LLC © 2026][r-license] and [AleksTomatoOnion © 2026][a-license]. If copying substantial code, retain each applicable copyright and permission notice; carry the complete licence including disclaimer. The converter's [README][a] excludes its logo and its licence requests intact attribution. Leave both logo files out. No demo art, palette collections, screenshots or example inputs selected for reuse.
- **BSD-3-Clause:** [DPID, © 2016 Nicolas Weber and Sandra C. Amend / GCC / TU-Darmstadt][d-license]. Its all-rights-reserved line is followed by a grant. Keep copyright, conditions and disclaimer in source and reproduce them in binary distribution materials; no implied endorsement. Do not treat a download link without such a grant as equivalent.
- **Apache-2.0 host:** these permissive code grants are candidates alongside Apache-2.0, not permission to erase upstream terms. Keep separate licence texts and provenance; follow [Apache §4][apache] for the host, including licence, applicable notices, marked modifications and relevant NOTICE credits. A research credit alone does not discharge copy obligations. Audit exact resolved dependencies, generated bindings, codecs, runtimes and redistributed binaries separately before bundling. None is approved by this review.
- **Scope of screening:** no express no-AI clause found in the four linked code licences or the linked project-page notices reviewed. This is not a training grant, a site-wide policy audit or clearance of third-party assets. Treat missing or ambiguous grants as reserved; stop at metadata for restricted material. No models, training sets, hosted demos or article illustrations needed.

## Proposed small test, not run

Make three original 1024² RGBA fixtures on the same transparent canvas: an **open-jaw wrench** with a hanging hole and a dark handle seam, a **ring** with an enclosed hole and one coloured stud, and a **leaf** with a thin stem, diagonal vein and two broad shade clusters. Render each once aligned and once shifted by 32 source pixels (half a target cell) without clipping. Duplicate with different hidden RGB at zero alpha. Define acceptable feature regions before seeing results.

1. Freeze framing, an original eight-colour palette plus transparency, binary coverage threshold 0.5, no dithering, no per-image tuning. Baseline: area-average premultiplied colour and coverage, unpremultiply visible cells, then nearest palette colour. Compare Pixagram balanced with fixed palette and a predeclared low-bridging variant. For a separate contour comparison, add a reduced line mask to the baseline using the same swatches. Do not credit a different palette or manual retouch to the algorithm.
2. **Proposed guided variant, scored separately:** mark a transparent corridor through the wrench mouth, both solid jaw tips, the hole centre and the seam endpoints. Choose occupancy before colour; reject candidates that violate these marks. Restore a connected seam within the handle, then merge stray colours only outside protected regions. Count annotation time. If marks collide in one cell, widen or simplify the design rather than silently closing the opening.
3. **Hard failures:** wrong size, extra visible colours, partial cutout alpha, visible changes from hidden RGB, disconnected handle or stem, missing tip, broken required line, lost stud, filled or leaking hole, or closed mouth. Check foreground and line paths with eight neighbours; require a four-neighbour transparent path from inside the jaws to the canvas edge and **no** such path from each hole. A large silhouette overlap cannot excuse a failed opening.
4. Blind-rank survivors at native size on light and dark backgrounds for recognition, silhouette and readable shade clusters. Record unplanned singletons separately from deliberate accents, stability across offsets, manual edits, elapsed time, peak memory and setup cost. Keep plain resize if the alternatives do not improve recognition or reduce repairs without new failures.
5. **Separate recovery control:** draw an original 16² sprite, enlarge it to 1024² by nearest neighbour, then make a mildly blurred and an uneven-cell copy. Compare automatic recovery with known-step reconstruction and the baseline. Record inferred dimensions before any correction, mask mismatches and exact swatch matches against the known original. A wrong grid fails recovery even if another resize conceals it.

[g]: https://cragl.cs.gmu.edu/pixelate/
[gj]: https://cragl.cs.gmu.edu/pixelate/journal.html
[p]: https://github.com/pixagram-blockchain/smart-downscaler/blob/2a1a4339e85cba4b39e888b8a3ed53de5f36b91e/README.md
[p-cli]: https://github.com/pixagram-blockchain/smart-downscaler/blob/2a1a4339e85cba4b39e888b8a3ed53de5f36b91e/src/bin/smart-downscaler.rs
[p-alpha]: https://github.com/pixagram-blockchain/smart-downscaler/blob/2a1a4339e85cba4b39e888b8a3ed53de5f36b91e/src/sampling/alpha.rs
[p-test]: https://github.com/pixagram-blockchain/smart-downscaler/blob/2a1a4339e85cba4b39e888b8a3ed53de5f36b91e/tests/release_gates.rs
[p-cargo]: https://github.com/pixagram-blockchain/smart-downscaler/blob/2a1a4339e85cba4b39e888b8a3ed53de5f36b91e/Cargo.toml
[p-license]: https://github.com/pixagram-blockchain/smart-downscaler/blob/2a1a4339e85cba4b39e888b8a3ed53de5f36b91e/LICENSE
[d]: https://github.com/mergian/dpid/blob/dba82881a1797a12df123a7de4079e54da24bcc1/README.md
[d-m]: https://github.com/mergian/dpid/blob/dba82881a1797a12df123a7de4079e54da24bcc1/matab/dpid.m
[d-cmake]: https://github.com/mergian/dpid/blob/dba82881a1797a12df123a7de4079e54da24bcc1/cuda/CMakeLists.txt
[d-license]: https://github.com/mergian/dpid/blob/dba82881a1797a12df123a7de4079e54da24bcc1/LICENSE.txt
[a]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/README.md
[a-pkg]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/package.json
[a-convert]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/src/pipeline/convert.ts
[a-lines]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/src/pipeline/lines.ts
[a-clean]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/src/pipeline/cleanup.ts
[a-pixel]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/src/pipeline/pixelate.ts
[a-ui]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/src/ui/SettingsPanel.tsx
[a-import]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/src/io/settingsFile.ts
[a-license]: https://github.com/AleksTomatoOnion/Pixel_Art_Converter/blob/c6b074e3348b59d1b45a696aa08f587e3035ead1/LICENSE
[r]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/README.md
[r-api]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/python/pixelfixer/api.py
[r-recon]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/python/pixelfixer/reconstruct.py
[r-py]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/python/pyproject.toml
[r-rust]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/rust/README.md
[r-cargo]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/rust/Cargo.toml
[r-license]: https://github.com/Retro-Diffusion/pixel-art-fixer/blob/ef376e57e1c272633ca2dbf5f29ec3fcf6596465/LICENSE
[apache]: https://www.apache.org/licenses/LICENSE-2.0.txt
