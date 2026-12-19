# Original inventory items

## Set the brief before drawing

Separate **what players should recognize** (subject, use, distinguishing feature, nearest lookalike) from **where it must belong** (vanilla or target inventory, neighboring items, native grid, states or tiers). A concept illustration can explain how a tool works without saying how to draw it in a slot. Agree on the deliverable, what's fixed, what's open and who will judge it. For critique only, propose the revision rather than changing the file.

Check the project's art and AI policy first. Confirm permission for each intended use: local inspection, showing references to a reviewer, AI input, generation, redistribution. Permission for one doesn't grant the others. Respect human-only rules; if unclear, ask before the affected step. Keep private material local. External processing needs explicit approval for the service, inputs and cost. Record provenance, restrictions and required credits or disclosures separately from blind review materials.

If using a concept prompt, carry the target into the prompt itself. For instance: “Minecraft inventory item, a single brass key. A forked bit and a hollow bow must read on a 16×16 grid. Flat side view, crisp clusters, empty space through the bow.” Replace these cues with the actual brief. Check the prompt for conflicting directions: painted reflections and dramatic lighting may help a material study but work against a small sprite. A concept is a sketch, not proof of inventory fit.

## Study peers by role

Inspect permitted examples visually. A local inventory view or user-approved sheet works; `mc-inspect`'s item reference discovery can shortlist candidates from local jars or zips if available. Measurements alone can't tell which examples matter.

- **Same subject:** what tells this object apart from similar ones, even across styles? Look at proportions, gaps and the angle that exposes the working part.
- **Target inventory:** which neighbors set the apparent weight, contrast, materials and level of detail? A different object in the same family may teach more here than the right object in another pack.
- **Positive and negative examples:** for each role, note a cue worth trying and a specific misread or mismatch to avoid. A strong subject example can be a poor style match. Distinguish user preferences from your guesses.

Turn observations into decisions in words. If peers are missing, ask for permitted examples or label the assumptions and work from the brief and [vanilla guidance](SKILL.md). Draw independently on a blank grid; leave source pixels, traced contours and distinctive motifs out of the design.

## Explore, inspect and redraw

Try materially different ideas within the brief. A change of pose might reveal a mechanism; an exaggerated proportion might give an ordinary object character. Follow the promising idea, including a departure from the peers if it reads better. There is no required composition, palette recipe or quota of variants.

Build on the delivery grid. Block in the large shapes and empty space first. Can you still identify the working part in silhouette? If a downscale closes a gap or loses a joint, redraw that part from the idea. For multiple resolutions, resolve the shapes at each native size; a scaled preview isn't another design. [Palette rows](DRAW-GRID.md) keep each sprite editable pixel by pixel and render the slot-size view.

**Check alignment where the design calls for it.** On a front-facing power cell, compare the casing shoulders across its centerline, then check how the contacts sit on the casing. On an angled wrench, follow the shaft into the head; the jaws may be offset on purpose. `draw_grid.py` reports the best vertical axis and how much of the silhouette mirrors; it doesn't judge whether the sprite should be symmetric. Keep intentional asymmetry. Shade the form for the light source rather than mirroring highlights with the outline.

**First view, every round:** show the entire sprite canvas in the same 64×64 px inventory area with identical background and spacing. Use nearest neighbor: 16×16 at 4×, 32×32 at 2×, 64×64 at 1×. Keep transparent margins; don't fit each silhouette to the box. Only after recording the first impression show native pixels and integer nearest-neighbor zoom for diagnosis.

Open the rendered choices. What did you see first? Which detail disappears, competes or looks out of place beside neighbors? Keep the original. Revise only for a visible problem or a specific alternative worth testing. Name the change and inspect both at slot size. For example, if a key reads as a spoon because its teeth merge into the shaft, try turning the teeth into profile and cutting a clearer gap. Say what improved and what was lost; keep the earlier version if it works better. If you can't view the images, request visual feedback and mark critique pending.

## Compare without giving away the answer

For a preference test, freeze the brief, controls, candidate files and questions before review. Keep unchanged prior attempts, including failures, and save revisions separately. To test a method, hold other inputs and effort constant; historical controls alone can't isolate its effect.

Shuffle controls and candidates together under neutral IDs. Keep the key, origins, resolutions, process notes and checker output out of sight. Use the same first view above. Ask an independent reviewer what each depicts before naming the subject, then give the same target context for all. Record each item's fit and appeal separately: reject, acceptable or favorite, with reasons. Allow all rejects, ties and no favorites. Lock responses before revealing the key; flag recognized controls or an unblinded review. Self-critique isn't an independent rating. If a control appears again, keep both ballots and flag changed ratings rather than counting the same sprite twice.

Report the original ratings apart from [technical checks](SKILL.md#4-automatic-check) and style distance. Check every delivery PNG; fix errors and explain remaining warnings. A pass doesn't earn a favorite, and a favorite doesn't waive a fix. Recheck changed files and seek fresh review for visible changes. Report whose judgment is still pending rather than claiming a winner or generalizing one reviewer's taste.
