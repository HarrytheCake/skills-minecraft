---
name: mc-cinematics
description: "Plan or edit Minecraft cinematic shots, camera paths and keyframes for a mod showcase. Connect or troubleshoot the ImmersiveCinematics Editor MCP bridge."
metadata:
  status: beta
---

# Direct an in-game showcase

**Beta:** uses SanZiNEO's [ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) and [ImmersiveCinematicsEditor MCP](https://github.com/SanZiNEO/ImmersiveCinematicsEditor/tree/main/tool/mcp). Live editing is *(unchecked)*. This workflow directs the camera before capture; cutting an existing recording is a separate task.

1. **Plan the shot.** Confirm the subject, observable change, framing, duration and whether the user wants a plan or an editor change. Write one row per shot: time range, subject, starting and ending pose, action cue and visible result. For a machine, establish its scale, keep the input face in shot through activation, then hold on the output. Use measured positions or mark them unknown. For scripted action, locate and read the cue in the target build. Derive its ID from the observed namespace and path; when a file can't be located, mark the cue unverified instead of guessing an ID or reporting a missing file. Separate proposed scenery from observed game state. Stop here for a storyboard.
2. **Check the connection.** Follow [MCP setup](MCP.md). Check the connected tool schemas and `editor_context` methods, workspace and current document. If unavailable, deliver the shot list and the manual preview steps below. An editor connection doesn't imply the game is connected.
3. **Anchor the camera.** When available, use `player_state` for a reference pose, `nearby_entities` for an entity subject and `pose_calculate` with `look_at` for angles from known positions. A registry entry is not a world position. For blocks, use the user's marked corners or measured coordinates. Keep private world details local. Done when the subject and camera endpoints are unambiguous.
4. **Edit the selected script.** Work on a new showcase script unless asked to revise an existing one. Use [the revision-safe sequence](MCP.md#edit-one-shot) to add or adjust the shot. Preserve unrelated tracks and triggers. Read the resulting timeline back and compare timing and framing with the shot list before saving. A successful save must identify the intended script and revision.
5. **Validate and preview.** In the selected local test world, use the installed mod's validation command (`/icinematics validate <script>` where supported) and the editor's preview. Without MCP, enter the same shot list in the editor using its current schema. Inspect the start, midpoint, end and each cut: look for clipping, unloaded chunks, reversed motion, hidden action and private overlays. Report observed issues or request those frames if the agent cannot see the preview. A valid script isn't a verified shot. Deliver script location, validation result, preview gaps and capture cues; recording and publishing need separate actions.
