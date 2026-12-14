# Glossary Map

## Contexts

- [Library](./docs/glossary/library.md): the skill collection itself: skills, plugins, profiles, buckets, how a skill gets in and graduates
- [Evaluation](./docs/glossary/evaluation.md): how the collection proves what it adds: stage checks, readiness gates, zero-shot trials, arms, art conditions
- [Release and evidence](./docs/glossary/release.md): getting one tested build to players: feature brief, checkpoints, tested jar, approval, submission versus publication, receipts
- [Inspection and style](./docs/glossary/inspection.md): reading other people's mods and packs: hosts, inspection reports, texture measurements, style files, outside-agent jobs

## Relationships

- **Library → Evaluation**: a beta skill graduates on real sessions; evaluation compares a profile against an arm without it.
- **Evaluation → Release and evidence**: readiness gates and zero-shot gates are passed with release evidence (tested jar, receipts), never with a plan or a compile.
- **Inspection and style → Release and evidence**: an add-on's host evidence (hash, stack, API hooks) is recorded at the brief checkpoint before any starter is chosen.
- **Inspection and style → Library**: style files live in the art skill (`minecraft-style-art`) and override its vanilla rules; the art conditions B and C in Evaluation differ only by them.
