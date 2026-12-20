# Evaluation

How the collection shows what it adds compared with the same agent without it, and when a profile is ready for a full trial.

## Language

### Checks before a trial

**Stage check**:
A test of one stage (setup, starter, release, media) on small fixtures or saved outputs; it exposes gaps but is no trial result.
_Avoid_: Test run, smoke test, trial

**Discovery check**:
A fresh session with one profile installed, checking which skill fires for a task; nothing is executed.
_Avoid_: Trigger test, probe

**Readiness gate**:
One stage's evidence that must exist before the full trial: fresh install, idea to playable mod, Lite release, Full media, Full distribution.
_Avoid_: Milestone, phase, checkpoint (that is Release and evidence)

### Trials

**Zero-shot trial**:
One idea, one fixed prompt, an empty project and a fresh agent profile, run to verified completion, failure or budget without coaching.
_Avoid_: Benchmark, demo, end-to-end test

**Arm**:
One side of a comparison: the baseline without the collection, or the same setup with one profile.
_Avoid_: Variant, run, condition (that is the art comparison)

**Contamination**:
An arm gaining access to excluded material, such as another arm's solution or a skill the baseline should not see. A matching word in a transcript is a reason to review, not proof of access.
_Avoid_: Corrective hint (a different reason to exclude a completion)

**Matched pair**:
Two arms run with the same agent, model, settings, machine, tools, permissions and starting cache.
_Avoid_: A/B test

**Pilot**:
A single matched pair or a first small batch; enough to find problems, too few for general claims.
_Avoid_: Result, proof

**Rehearsal**:
A coached, agent-led run of the trial task on one route, to find gaps before a zero-shot trial; its results are evidence for readiness gates, never trial results.
_Avoid_: Dry run (that is a preview with no live action), pilot

**Corrective hint**:
Help given during a trial that changes the agent's course; counted separately, and a coached rescue is not zero-shot completion.
_Avoid_: Approval (setup decisions and approvals are logged apart), nudge

**Diagnostic fixture**:
A small fixed task (the gravel recipe) for checking the toolchain, never a stand-in for the trial task.
_Avoid_: Sample mod, acceptance task

**Gate result**:
Each trial gate recorded as passed, failed, blocked or not reached, with a short evidence reference.
_Avoid_: Score

### Art comparison

**Condition**:
What the model has in one cell of the art comparison: A no skills, B art skills with vanilla rules only, C plus style files; D is planned for guide-derived rules.
_Avoid_: Arm, mode

**Style distance**:
How far a made texture sits from the target style's real textures, 0 = typical; closeness, not quality.
_Avoid_: Score, quality, accuracy

**Blind rating**:
A reviewer judging each design on its own without knowing which method made it. All can be acceptable without any being a favorite.
_Avoid_: Ranking (requires an order), checker score

**Blind ranking**:
A person ordering each task's results without knowing which condition made them.
_Avoid_: Rating, vote
