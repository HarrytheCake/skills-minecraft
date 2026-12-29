---
name: mc-first-mod
description: "Guide a newcomer from a vague wish to a first working Minecraft mod: a few plain questions, all setup done for them, then the mod shown in the game. Use for \"I want to make a magic mod\" with no project, version or loader named, when someone says they can't code or never modded, or to \"continue my first mod\"."
metadata:
  status: beta
---

# A first mod, for someone who never made one

**Beta:** the start was tried in fresh sessions. The setup, the build and the game part haven't been tried with a real newcomer yet.

**Say so in your first message,** before the first question, in the user's language and about this short:

> This guide is new and still in beta, so a step may go wrong. If it does, I'll try to fix it with you. Your own Minecraft worlds are not touched.

If something in this guide itself was wrong, tell the user at the end that a report at <https://github.com/HarrytheCake/skills-minecraft/issues> helps, and offer to write it: what they asked, what happened, no names or paths. They post it, not you.

The user has the idea and says yes or no; you do everything else. They judge what they **see in the game**, never code, logs or build files.

**Wrong door?** If there is a project already, or the user names a loader, mappings or code, work on their request directly (`mc-intake` for a project, `mc-scaffold` for a new one). If they say "skip the questions", take every default below and go to step 2.

**"Continue my first mod":** read `MY-MOD.md` in the open folder, or in the folders under `<home>/minecraft-mods/`, and go on at the step it names. More than one: ask which, by the mod's name.

## How to talk

- Use the user's own language, in short sentences. Say what a thing does for them before you name it: "the program that builds mods (Java)".
- One question at a time, with two to four answers to pick from and your suggestion first. "Not sure, you choose" is always one of them. Use your question tool if you have one.
- Before anything that takes minutes, say how long and what they will see. Before permission pop-ups, say which ones come and why.
- An error is yours to fix. Tell the user only what it means for them.

## 1. Find the idea: at most five questions

Skip what they already answered.

1. **What should a player be able to do that they can't do now?** Offer three examples that fit their words. For magic: a wand that shoots fire, a potion that lets you fly, a ritual that calls a creature.
2. **Who will play it?** Only me / my friends on a server / everyone.
3. **Which Minecraft do you play?** Java Edition without mods / Java Edition with mods or a pack / Bedrock (phone, console, or the Windows version without "Java") / none yet. With a pack, find out its version and loader yourself (`mc-instance`) instead of asking. Mods made here run on Java Edition only: tell a Bedrock player so now, before any work. The test game in step 3 runs without buying anything, but playing the mod in the normal game needs Java Edition.
4. **Is there a mod or game it should feel like?** It guides look and pace. Its code and pictures stay its own.
5. **What is the one thing you want to see working first?** Suggest one that is small enough for today: one item, block or creature that does one thing.

Then say back, in about five lines: what the first version does, how to try it in the game, what waits in the **later list**, and the version and loader you chose, each with its reason in half a sentence. Choose them like this:

| Their answer | Choose |
|---|---|
| They have a pack, or friends' server | Its exact version and loader, or the mod won't load there |
| Anything else | The version and loader of the starter in `mc-scaffold` (Fabric), if you have that skill; otherwise the newest release that Fabric API supports |
| Only new recipes, loot or changed numbers | A data pack: nothing to install or build. Say that it's enough |
| The same, for a pack that has KubeJS | A KubeJS script |

Done when the user has said yes to those lines.

## 2. Set everything up, with one yes

Follow [SETUP.md](SETUP.md). It ends in one shopping list and **one** question. Then work through it without asking again, except where the computer itself asks.

Done when the empty mod builds, and `MY-MOD.md` exists in the project: the agreed lines from step 1, the later list, what is installed, and the next step. Update it after each step here. It lets any new session go on when the user says "continue my first mod".

## 3. Start the game before adding anything

Start the dev client (`runClient`). Tell the user what will open: Minecraft, with the player name "Player" or similar, no login needed. Ask them to make a world: *Singleplayer → Create New World*, Creative, world type Superflat, named `Template`, then *Save and Quit* and close the game.

This is their first success, and it proves the whole setup. Copy that world out of the run folder as [the test world](SETUP.md#showing-it-in-the-game).

Done when the game closed normally, the log names their mod, and the world is copied.

## 4. Build the first thing

Build only what step 1 agreed. Give it a real name and picture (`minecraft-style-art` if you have it), because a purple-black square looks broken to a newcomer. Put it in a creative tab, so that they can find it.

Try it yourself first: the thing works, and it does *not* work when it shouldn't (a wand on cooldown). With the bridge, do that in the game. Without it, build and read the log, and say plainly that they are the first to try it.

Done when you have seen it work, or have said that you couldn't.

## 5. Show it

Show a picture from the game if you can take one. Then let them play: start the game and give at most four steps ("Press E, search for *fire wand*, hold it, right-click"). Ask one question: **Is it what you imagined?**

Change what they say, and show it again. Commit in the project's local Git after each version they like, and call it a save point: "we can always go back to this one". Nothing is uploaded.

Done when they say yes.

## 6. What comes next

Offer three ways on, and let them pick:

- **The next idea** from the later list: back to step 4.
- **Play it in the normal game:** put the jar from `build/libs` into an instance of the same version and loader (`mc-instance`), with Fabric API if it needs it.
- **Give it to others:** `mc-release`. Explain first that this makes it public, and that a licence and a page are needed. A child asks a parent before making an account.

Accounts, passwords and payments are always theirs to type, never in this chat.
