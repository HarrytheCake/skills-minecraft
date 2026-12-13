---
name: mc-workflow
description: Coordinate or resume a multi-stage Minecraft mod release from an idea through build, gameplay checks and release preparation, with optional Full media handoffs. Track blockers and reuse unchanged work.
metadata:
  status: beta
---

# Coordinate a Minecraft release

**Beta:** one build target per workspace. The [checkpoint helper](scripts/workflow.py) tracks local files, not truth, tool execution or permission. It never builds, uploads or marks anything published. Use a narrower skill for a single task.

1. **Set the finish line.** Agree on the player-visible change, acceptance checks, target, requested outputs and limits on downloads, time and spending. Use an existing private work folder with the actual project in a child directory so the starter can still receive an empty folder. Keep checkpoints outside version control. Never store secrets, personal data, raw logs or approvals there.
2. **Start or resume.** Run `python scripts/workflow.py <work> status` from this skill folder if `.mc-workflow.json` exists. Otherwise run `python scripts/workflow.py <work> init --profile lite` or `--profile full --include guide video narration thumbnail post` with **only requested** outputs. Full without extras plans the core release only. Use a separate workspace per target or changed scope. These flags do not install skills.
3. **Work from `ready`.** Check available skills and tools, then follow [the evidence checklist](STAGES.md) for one ready stage. Use the project's current facts and the narrowest applicable skill. On resume, recheck external facts such as selected JDK and permissions; hashes only cover declared local files. A blocked stage needs a decision or repair, not a blind retry. Independent branches can continue.
4. **Record the result.** After verifying the stage, run `python scripts/workflow.py <work> record <stage> --evidence <files...>` with workspace-relative paths using `/`. Add `--input <paths...>` for sources and configuration, required for `build`. For a failed or interrupted attempt use `--blocked test` instead of files; other reasons: `setup`, `budget`, `decision`, `permission`, `tool`. Include `--tokens N --seconds N` per attempt when measured. Omit unknown values. Only one writer at a time.
5. **Recheck and hand off.** `status` recomputes SHA-256 over declared files and directory contents. Resolve the first stale prerequisite, not all downstream work. A changed checkpoint invalidates dependent stages only. Stop at the requested milestone or a blocker. Report evidence, skipped checks and costs (null means incomplete telemetry). `preparation_recorded` means all planned checkpoints are present and unchanged, **not** that they passed independent review or were published.

Live actions are separate. Obtain explicit approval for the exact release and independently for each social job. Reconcile existing submissions and receipts before any retry, even after invalidation. A new checkpoint never clears a pending upload.
