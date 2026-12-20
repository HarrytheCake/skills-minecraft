# Lite comparison integrity (evaluator only)

Use the same trusted checkout and Python 3.9+ throughout. Commands below start at the repository root. Replace `RUN` with a new absolute directory outside the repository, with no links or `..` components. Keep pins, records and transcripts private, **outside** that directory. These checks neither authorize nor launch a trial.

## Before setup

```text
python -I evals/zero-shot/prepare_lite.py RUN
python -I evals/zero-shot/audit.py inputs RUN
python -I evals/zero-shot/audit.py inputs RUN --sha256 PIN
```

1. Immediately after trusted preparation, require exit 0 and `Prepared inputs match`. Save the printed SHA-256 of the exact inventory bytes in an independent evaluator record inaccessible to the arms. The first check cannot establish provenance on its own.
2. Just before setup, replace `PIN` with that original lowercase digest and require the same success. Stop on any mismatch; investigate or prepare afresh rather than updating the pin. Keep the tree idle during checks: this is not protection against concurrent changes.
3. Only then copy conditions to a separate run record and follow the [isolation and authorization steps](../../docs/ZERO-SHOT.md). This is a **pre-setup** check, not a way to validate projects after work begins.

The checker compares the inventory and actual bytes to the checkout's Lite export, prompt and example conditions. It expects both empty projects and the empty baseline profile. Even extra hidden files or directories, redirected nodes, hard-linked files and case collisions fail. A checkout change can invalidate the comparison.

## After each authorized arm

```text
python -I evals/zero-shot/audit.py transcript --arm baseline --run-root RUN BASELINE.jsonl
python -I evals/zero-shot/audit.py transcript --arm lite --run-root RUN LITE.jsonl
```

Supply the optional `--run-root` from the independent preparation record, never from a transcript. Only that absolute POSIX or drive-letter root at the start of a path into the selected arm's project or profile gets a prefix exception. Path exceptions require a whole value, not a suffix or partial argument. Only a simple `cat` command with one unquoted path gets its operand checked separately. Quoting, spaces, shell punctuation or multiple arguments can therefore leave legitimate reads flagged for review. Paths into another run’s `baseline/project`, `baseline/profile`, `lite/project` or `lite/profile` remain suspect even under an unrelated parent name. Without the root, evaluation paths remain suspect.

Use complete UTF-8 JSONL, one object per line. Supported evidence includes Claude `message.content` tool blocks, direct `tool_use` (name and object input) and `tool_result` blocks, `toolUseResult` / `tool_use_result` (including Read text results with nonblank `file.filePath` and `file.content`), nested progress messages and shell progress strings (`output`, `fullOutput`, `stdout`, `stderr`). Progress data accepts only these output fields, a nested `message`, optional string `agentId` and `prompt`, and an optional `type` (`agent_progress` or `bash_progress`). Extra fields fail even alongside valid output. Common calls require a nonblank primary argument (e.g. `file_path` for Read, `command` for Bash), not just a description. The checker scans tool strings, not ordinary conversation, session metadata or the contents of referenced files. It never executes recorded commands.

- **Exit 0:** no indicators in supplied tool evidence. This does **not** establish isolation or completeness.
- **Exit 1:** stop and review locally. Findings give categories and one-based line numbers, not private content (line 0 means opening failed). Missing, malformed, unsupported, empty or visibly truncated evidence also blocks the check. Recover complete records; don't delete suspect lines. Exit 2 indicates incorrect usage.

The scan folds case and slashes and looks for plugins, repository, evaluation and sibling-arm references and collection skill use. The scan ignores a Gradle `plugins {` header only when the brace is on the same line. A `plugins` listing followed by JSON on the next line still triggers review. Only Lite can use modding skill names and exact exported skill files at paths like `lite/profile/skills/mc-intake/SKILL.md` or `../profile/skills/mc-intake/SKILL.md` from its project. A matching path spelling cannot prove where a read resolved.

**Manually review both arms before scoring.** Check discovered skills, working directories, permissions, commands, results, subagent records and transcript coverage against the locked conditions. A listing or quoted example can trigger a flag without a read. Renamed paths, shell expansion, encoded data, omissions, whole missing lines and accesses outside recorded tools can escape detection. Resolve every flag and evidence gap; exclude contaminated or unverifiable comparisons.
