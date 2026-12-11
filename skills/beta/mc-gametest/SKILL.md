---
name: mc-gametest
description: "Write automated tests for a Minecraft mod: JUnit for pure logic, GameTests that run in a headless server world (Fabric, NeoForge, Forge), Fabric client game tests, and running them in CI. Use when adding tests to a mod, when a bug needs a regression test in a real world, or when setting up tests in CI."
metadata:
  status: beta
---

# Automated tests (JUnit and GameTest)

**Beta:** drafted from the loaders' docs and their published jars, with no real project's GameTests run through it yet. The projects it was drafted from are client-side and test with JUnit plus dev-client self-tests (`mc-dev-client-test`).

**The official docs are the source.** Read the page for the project's version, since game tests changed shape at 1.21.5:
- [Fabric: automated testing](https://docs.fabricmc.net/develop/automatic-testing) (JUnit with `fabric-loader-junit`, server and client game tests).
- [NeoForge: game tests](https://docs.neoforged.net/docs/misc/gametest).
- [Forge: game tests](https://docs.minecraftforge.net/en/latest/misc/gametest/).

## Which API by version (checked in the published jars)

| | Before the rewrite (≤ 1.21.4) | After (vanilla `test_instance` / `test_environment` registries; absent in 1.21.4, present in 1.21.10) |
|---|---|---|
| Fabric | `fabric-gametest` entrypoint, class implementing `FabricGameTest`, vanilla `@GameTest` methods, `FabricGameTest.EMPTY_STRUCTURE` for no structure | Fabric's own `@GameTest` (`net.fabricmc.fabric.api.gametest.v1`), `CustomTestMethodInvoker`; Loom `fabricApi { configureTests { … } }`; client tests via `fabric-client-gametest` |
| NeoForge | `@GameTestHolder`, `@PrefixGameTestTemplate`, `RegisterGameTestsEvent` (checked 20.4, 21.1) | `RegisterGameTestsEvent` with `registerEnvironment` / `registerTest`, or `test_instance` JSON from datagen; `runGameTestServer` (26.1 docs) |
| Forge 1.20.1 | `@GameTestHolder`, `@PrefixGameTestTemplate`, `RegisterGameTestsEvent` | n/a |

## Steps

1. **Pick the cheapest test that catches the bug:**
   - Pure logic (parsing, maths, config, state machines) gets **JUnit**: plain, or `fabric-loader-junit` when it touches Minecraft classes. It runs in seconds.
   - Behaviour in a world (blocks, machines, entities, recipes, redstone) gets a **GameTest**.
   - Screens and rendering get a **client game test** (Fabric) or a self-test mode (`mc-dev-client-test`).

   Done when each planned test has a kind.
2. **Set it up** from the docs page for your loader and version: the source set (Fabric's separate `gametest` source set, or the main one), the run configuration (`runGameTestServer`, `runClientGameTest`, `build`), and EULA acceptance for the run.
3. **Write each GameTest small:**
   - One behaviour per test, in the smallest structure that holds it (or an empty one).
   - Set the state up in code, act, then assert through the helper (`GameTestHelper` / its Yarn name).
   - Give it a tight tick limit.
   - Never depend on another test's world state or on randomness without a fixed seed.
4. **Regression tests:** for a bug fix, write the test first and watch it fail on the old code, then pass with the fix.
5. **Run headless, then in CI:**
   - The game-test server exits non-zero when a required test fails, so CI can gate on it (`mc-mod-ci`).
   - In game, `/test` runs tests by hand (`run`, `runall`, `runfailed`, …), which helps while writing them.

   Done = the suite passes locally and on CI, and each test has failed at least once (a test that never failed may not test anything).

## Rules

- Structures (`.nbt`) live in `data/<namespace>/structure/` (`structures/` before 1.21; see `mc-datapack`). Save them from the in-game structure block and keep them small.
- A flaky test is a bug: fix the timing or the state it depends on, never add retries to hide it.
