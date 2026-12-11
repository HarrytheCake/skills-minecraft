# mc-modding: Claude Code skills for Minecraft mod development

Skills for working on Minecraft mods and modpacks across projects, loaders and versions: Fabric, NeoForge and Forge, from 1.20.1 to 26.x. They hold what is the same in every project. Each project's own `CLAUDE.md` and project skills hold its remotes, release steps and rules.

## Install (Claude Code)

```
claude plugin marketplace add HarrytheCake/skills-minecraft
claude plugin install mc-modding@skills-minecraft
```

Add `--scope project` to the install to turn it on for one project only. Run `claude plugin marketplace update skills-minecraft` to pull new versions.

## Skills

All skills are model-invoked: Claude reaches for them when the task matches, and you can also type `/<name>`.

### dev

| Skill | Use it when |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | Starting work in a Minecraft project Claude doesn't know yet, or a request with no version or loader given |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | Moving a mod to another Minecraft version or loader, or code that breaks across versions |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | Checking a mod in a running dev client: smoke test, self-test mode, screenshots |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | A crash, a mixin failure, a mod that won't load, or a mod conflict |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | Reading or changing a Prism Launcher instance: mods, configs, logs |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | Shipping, bundling, porting or borrowing from someone else's mod, code, art or text |

### art

| Skill | Use it when |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | Making or reviewing vanilla-style models and pixel textures |

## Contributing

Read [`AGENTS.md`](AGENTS.md) (how skills here are written) and [`SCOPE.md`](SCOPE.md) (what gets in). Plans: [`docs/PLAN.md`](docs/PLAN.md).

## Licence and credits

Apache-2.0 ([`LICENSE`](LICENSE)). Credits for outside material, including the Blockbench Wiki "Minecraft Style Guide" behind the art skill, are in [`NOTICE`](NOTICE). Minecraft is a trademark of Mojang Synergies AB; this project is not affiliated with Mojang or Microsoft.
