# Release and evidence

Getting one tested build of a mod to players, and later to an audience, while every claim and every live action rests on recorded evidence and separate permission.

## Language

### From idea to tested build

**Feature brief**:
One player-visible change written as a goal, a reproducible check and a negative control.
_Avoid_: Spec, ticket, idea

**Negative control**:
The same check with one condition changed so the feature must not activate.
_Avoid_: Edge case, failing test

**Starter**:
A generated first project (the bundled standalone Fabric one, or a loader's own generator); a compiled starter proves neither loading nor gameplay.
_Avoid_: Template, scaffold (that is the action), boilerplate

**Self-test attempt**:
One instrumented run with its own identity, side, expected assertions, fresh results and actual exit status. A retry is a new attempt.
_Avoid_: PASS line, gameplay proof

**Runtime jar**:
The jar a clean project build produces for players, as opposed to a sources jar or a smoke jar.
_Avoid_: Build, artifact (alone), output

**Tested jar**:
The runtime jar whose SHA-256, ID and versions were saved at test time with the results; only it can be released.
_Avoid_: Release candidate (until compared), latest build

### Recording progress

**Checkpoint**:
A stage's recorded evidence and inputs, rechecked by hash on resume.
_Avoid_: Save, snapshot, milestone

**Evidence**:
The files that show a stage was done (outputs, test reports), never a plan.
_Avoid_: Proof, logs (alone), notes

**Invalidation**:
A changed input making a checkpoint stale and, with it, only the stages that depend on it.
_Avoid_: Reset, rollback

**Blocker**:
A recorded reason a stage can't go on (setup, budget, decision, permission, tool, test); needs a decision or a repair, not a blind retry.
_Avoid_: Error, failure (alone)

**Release brief**:
The local hand-over from a release to Full work: release, supported builds, public link, verified highlights, approved media, sources.
_Avoid_: Press kit, summary

**Take**:
One continuous recording from an identified build and source, with a known duration and audio state. A camera timeline is a plan for a take, not footage.

**Camera export**:
A silent take sampled at fixed camera times. The world simulation can advance independently. A real-time preview recording instead keeps the timestamps of the frames it receives.

### Going live

**Destination**:
One place a release or post goes: a repository's releases, a Modrinth project, one social account.
_Avoid_: Platform (alone), target (that is a game/loader version)

**Route**:
The way a post reaches a destination (an MCP provider, a CLI uploader, a custom adapter); never switched automatically after a failure.
_Avoid_: Integration, channel

**Preview digest**:
The SHA-256 over exactly what would go out (files, notes, identity, destination); it identifies content and is not permission.
_Avoid_: Approval token, signature

**Approval**:
The user's explicit permission for one exact preview at one destination; a release never approves a post.
_Avoid_: Confirmation, go-ahead (when vague), authorisation by default

**Submission**:
What the uploader did: an upload, schedule, pending review or successful exit.
_Avoid_: Publication, post (as if live)

**Publication**:
The release or post seen as its intended audience would see it, with matching bytes or content and a stable ID.
_Avoid_: Upload, submit, push

**Reconcile**:
Checking the destination's real state after an uncertain result before doing anything else; never resending.
_Avoid_: Retry, resync

**Receipt**:
The sanitised record of one destination's observed outcome; a pending marker is the record of a submission not yet confirmed.
_Avoid_: Log, confirmation email
