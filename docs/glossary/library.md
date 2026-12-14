# Library

The public collection of Minecraft modding skills that any agent reading the Agent Skills format can install, kept general so more than one project can use it.

## Language

### Packaging

**Skill**:
One folder with a `SKILL.md` (plus its own references and scripts) that stands alone when an installer copies it by itself.
_Avoid_: Prompt, command, recipe

**Plugin**:
A named, versioned set of skills with its own manifests: `mc-modding` at the root and `mc-creator` in `creator/`.
_Avoid_: Package, extension, bundle

**Profile**:
What a user chooses at install time: Lite or Full.
_Avoid_: Edition, tier, plan

**Lite**:
The profile for building and shipping the playable mod or pack; it is the `mc-modding` plugin alone.
_Avoid_: Basic, core

**Full**:
Lite plus `mc-creator`, for explaining or promoting a release outside the game (guides, video, posts).
_Avoid_: Pro, complete, creator edition

**Folder export**:
A filtered copy of one profile's skills, one folder per skill, for agents that install from a folder instead of a plugin.
_Avoid_: Build, bundle

**Bucket**:
The topic folder a skill sits in under `skills/`: `dev`, `art` or `beta`.
_Avoid_: Category (that is the marketplace field), section

### Lifecycle

**The bar**:
The three conditions every new skill or change clears: an observed failure, use in more than one project, and not cheaply looked up.
_Avoid_: Criteria, requirements

**Observed failure**:
A real session that went wrong or needed the same explanation again, with what was asked, what the agent did and what was expected.
_Avoid_: Idea, nice-to-have, gap (when nothing has happened yet)

**Beta**:
A skill's maturity mark: either a general game-development skill or a Minecraft skill no real session has used yet. Says nothing about the profile.
_Avoid_: Experimental, preview, Full-only

**Graduate**:
A beta skill moving to its topic bucket after real sessions used it and their fixes are in.
_Avoid_: Promote, release, stabilise

**Unchecked**:
A version boundary or API claim not yet confirmed in a real build, marked *(unchecked)* where it is written.
_Avoid_: Unverified, TODO, probably

### Writing

**Trigger**:
A skill's description, loaded every turn, that decides when the agent reaches the skill: one trigger per distinct case.
_Avoid_: Summary, blurb

**Fire**:
A skill loading on its own from its trigger in a fresh session, without being named.
_Avoid_: Invoke (that is a person or agent asking for it by name), run

**Completion criterion**:
The checkable condition that ends a step ("exit 0 and the PASS line").
_Avoid_: Goal, until it works

**Agent file**:
A project's own instructions for agents (`AGENTS.md`, `CLAUDE.md`, …), where project-specific remotes, release steps and names belong.
_Avoid_: Config, prompt file

**Credit**:
The `NOTICE` entry (author, title, link) and the first-lines mention that every outside source gets.
_Avoid_: Attribution (alone), thanks
