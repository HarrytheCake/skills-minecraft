# Style description by an outside agent

Only when the user wants a written style description. It needs the measurements from [Style: textures and multiblocks](SKILL.md#style-textures-and-multiblocks), including the art rights noted in its first step. Only `run` sends anything off the machine, and only the scrubbed job folder.

1. **Build the job:**
   `python scripts/agent_job.py brief mc-inspect-out --name <job> --pack <instance> --about "<what to describe>" --input mc-inspect-out/textures/<ns>.md --input <sheet.png> … --input mc-inspect-out/multiblocks/summary.md --image-rights "<mod: art licence, source, why sending is allowed>"`
   It refuses on any path, e-mail, UUID or account name left in the inputs: fix the source or leave the file out, never edit the check. PNG inputs need `--image-rights`; without a clear right to send a sheet, send only the `.md` measurements.
2. **Run it.** Read `brief.md`, then `python scripts/agent_job.py run mc-inspect-out/jobs/<job>` (Antigravity CLI `agy`, read-only plan mode, several minutes; ask the user before the first run in a project, since it sends the job folder to their outside agent). Without `agy`, the script prints the manual route for any other agent. Done = `check` prints PASS.
3. **Review before use.** The main agent checks each rule of `report.md` against the numbers and sheets it cites, drops what they don't show, and keeps the Open questions for the user. Done = every kept rule traced to its source. Only then does it feed art work (`minecraft-style-art`) or a multiblock design.
