---
name: game-balancing
description: "Balance a game's numbers, difficulty, economy or matchups with research-backed rules and a Python toolkit: win rates, Elo, teams, DDA, pacing, fair randomness, economies, idle math, Monte Carlo sims with reaction/chance/pause, exploit search, sensitivity, calibration, learning curves, playtests, charts."
metadata:
  status: beta
---

# Game balancing

> **Beta.** A general game-design skill, not written for Minecraft. For a mod, model the mod's own mechanics (drop rates, mob stats, progression, server economy) and apply the same steps; Minecraft-specific guidance may be added later.

Help the user find and fix balance problems with numbers, and justify each
change with evidence. Resources that ship with this skill:

- `scripts/balance_tools.py`: reusable formulas (standard library only).
  Import it or run it from the command line (`python balance_tools.py -h`).
- `scripts/example_survival_upgrades.py`: a complete worked example (a
  Frostpunk-like survival economy) that uses every simulation tool. Copy its
  structure for the user's game.
- `references/research-findings.md`: what studies agree and disagree on, with
  DOIs. Read it before recommending difficulty targets, DDA, handicaps,
  learning-curve goals, randomness or monetization.
- `references/playtest-template.md`: how to run and analyse a playtest of
  perceived balance (sample sizes, validated questionnaires, protocol).

## 1. Pin down the balance question

Ask only what changes the analysis, and skip what the user already said:

- **Kind of balance:** competitive between options (heroes, decks, factions,
  weapons), difficulty against the player (single-player, PvE), between players
  of unequal skill (handicaps, matchmaking), a resource economy (4X, RTS,
  city-builder, survival: income, upkeep, shortages, snowballing),
  incremental progression (idle games: cost curves, pacing, prestige), or the
  learning curve (onboarding, mastery, depth).
- **Data available:** design spreadsheet (stats/costs), playtest results,
  telemetry (wins, deaths, reaction times, decisions, sessions), or nothing yet
  (theory-craft + simulation).
- **Goal:** equal win rates, a target difficulty band, closer matches,
  retention, or "easy to learn, hard to master".

## 2. Pick the formulas

| Problem | Functions in `balance_tools.py` |
|---|---|
| Is this option over/under-powered, or is it noise? | `wilson_interval`, `is_imbalanced`, `games_needed` |
| First-player / side advantage | `first_player_advantage` |
| Expected outcome, matchmaking, turning "wins 70%" into a number | `elo_expected`, `elo_update`, `rating_gap_for_win_prob` |
| How hard is each level/enemy? What setting hits a target success rate? | `fit_logistic`, `success_probability`, `difficulty_for_target` |
| Runtime difficulty adjustment | `dda_step` (proportional controller with deadband and clamps) |
| Pacing: tension and relief cycles (Left 4 Dead-style AI Director) | `IntensityDirector` (build-up, peak, relax) |
| Scripted attack/rest waves (Pac-Man scatter/chase) | `WaveSchedule`, `PACMAN_WAVES`, `rest_fraction` |
| Are the enemies fun to play against, not just strong? | `interest_metric` (challenge, behaviour diversity, spatial diversity) |
| Combat stats | `effective_hp`, `armor_to_reduction`, `dps`, `time_to_kill`, `duel_winner`, `lanchester_square` |
| Costs and item value | `power_curve_cost`, `value_per_cost`, `outliers` |
| Resource economy (4X, RTS, city-builder, survival): flows, shortages, investments | `simulate_economy` (sources, drains, converters), `runway`, `payback_time`, `snowball_ratio` |
| Incremental / idle progression | `idle_next_cost`, `idle_bulk_cost`, `idle_max_affordable`, `tiered_cost`, `tier_multiplier`, `generator_chain`, `time_to_afford`, `best_purchase`, `prestige_gain`, `prestige_gain_log` (log space for numbers past 1e308) |
| Win rate or score when time, reaction speed and chance all matter | `PlayerProfile` (reaction time, APM, decision quality), `hick_time`, `fitts_time`, `monte_carlo_winrate`, `monte_carlo_score` |
| Pause, slow motion, fast forward (thinking time) | `PlayerProfile(game_speed=..., pause="none"/"manual"/"auto")`, `effective_decision_quality` (speed-accuracy trade-off) |
| Which strategy / upgrade path wins at each difficulty and skill level? Is one dominant? | `strategy_grid`, `best_by_cell`, `dominant_strategies` |
| Strategies nobody listed: will players find an exploit? | `search_strategies`, `mutate_sequence` |
| Which resources/upgrades are mandatory, optional or traps? | `restricted_play` |
| Which numbers matter most; is the balance fragile? | `sensitivity` (elasticity per parameter) |
| How much is skill vs luck, and does difficulty change it? | `skill_share` |
| Fit the models to real players | `fit_reaction`, `fit_apm`, `fit_decision_curve`, `profile_from_logs`, `calibrate_model`, `fit_learning_curve` |
| Learning curve, onboarding, mastery, depth | `practice_progress`, `learner_at`, `learning_curve`, `mastery_profile`, `skill_chain_length` |
| Matchups / metagame health | `read_matrix`, `average_winrates`, `dominated`, `nash_mix`, `metagame_error` |
| Match closeness and suspense | `score_differential`, `lead_changes` |
| Handicaps for unequal players | `assist_strength` |
| Retention after wins/losses | `churn_by_streak` |
| Randomness that feels fair: streaks, pseudo-random, pity, collections | `streak_probability`, `prd_constant`, `PRDRoller`, `pity_distribution`, `expected_draws_to_collect` |
| Playtests and perceived balance | `ab_sample_size_proportions`, `ab_sample_size_means`, `two_proportion_test`, `spearman`, `perceived_vs_measured`, `likert_summary`; protocol in `references/playtest-template.md` |
| Teams and asymmetric sides | `team_win_prob`, `balance_teams`, `side_advantage` (side worth N rating points), `composition_winrates` |
| Live-service economy and monetization | `simulate_money_supply`, `steady_state_money_per_player`, `gini`, `spend_concentration`, `pay_to_win_check`, `grind_hours_equivalent` |
| Charts (optional matplotlib) | `plot_series`, `plot_heatmap`, `plot_strategy_grid`; the example renders both with `--charts` |

Compute with code, not by hand: load the user's data with pandas or csv, call
the functions, and show the numbers. When the dataset is large, add charts.

## 3. Simulation workflow

For games where outcomes come from many interacting resources (upgrades,
time, reaction speed, random events), follow this order:

1. **Model.** Write `simulate(rng, strategy, player, difficulty, tuning=...,
   score=False)` returning win/loss, or a number when `score=True` (days
   survived, points, time to clear). Put every resource in it: currencies,
   the action budget (`player.actions_in`), reaction checks
   (`player.reacts_in_time`), decisions (`player.effective_decision_quality`)
   and chance events (`rng`).
2. **Calibrate.** If any data exists, fit `PlayerProfile`s from logs and the
   model's unknown numbers to observed win rates (`calibrate_model`), and fit
   practice rates with `fit_learning_curve`. Without data, say plainly that
   results show the model's logic, not real players.
3. **Map strategies.** `strategy_grid` + `dominant_strategies` over player
   types × difficulties; then `search_strategies` for builds nobody listed.
   Report "no dominant strategy" only after the search.
4. **Probe.** `restricted_play` for mandatory/optional/trap resources;
   `sensitivity` for fragile numbers; `skill_share` per difficulty and time
   mode.
5. **Learning curve.** `learning_curve` with `score=True` from a novice to an
   expert profile, summarised by `mastery_profile` and `skill_chain_length`.
6. **Tune and repeat**, changing one or two numbers at a time.

## 4. Rules from the research

Apply these when recommending changes (details and sources in the reference):

1. **Check sample size before calling something imbalanced.** A 54% win rate
   over 200 games is noise; resolving ±2 points takes about 2,400 games.
2. **Avoid extremes, but don't chase an exact 50%.** Far-too-easy and
   far-too-hard reliably hurt experience; fine-tuning toward one success rate
   has weak evidence of raising enjoyment or retention. Use a target band.
3. **For mixed-skill multiplayer, assist the weaker player** and scale help
   with the skill gap. Prefer subtle, in-fiction help over explicit handicaps
   (explicit ones lowered self-esteem). Expect closer games, not reversed
   outcomes. Whether to disclose assistance is unresolved: let the user decide.
4. **Don't make enemies optimal; give them breathing gaps and distinct roles.**
   Near-optimal Pac-Man ghosts scored as less interesting than ghosts that
   sometimes fail (Yannakakis & Hallam). Pac-Man's scatter/chase waves and the
   L4D Director's relax phase both build rest into the pressure.
5. **Never visibly throw the game.** An AI that eases off at the end to let
   the player win was the least enjoyed.
6. **Give players some control** over difficulty, ideally built into the game
   world and offered periodically.
7. **Treat DDA as a modest gain**, and control for expectations in playtests:
   telling players a game adapts raises immersion by itself.
8. **Simulation flags problems; humans confirm them.** Agent win rates are a
   proxy for perceived balance, not the same thing.
9. **Balance each time mode separately.** Pause and slow motion turn
   mechanical skill (reaction, APM) into strategic skill (decision quality),
   so the best strategy and the right difficulty can change. Multiplayer
   usually can't pause freely, so check it apart from single-player.
10. **Search for exploits before shipping, and flag fragile numbers.** Players
    collectively out-search designers. A parameter with |elasticity| above ~2
    will turn small patches into big swings.
11. **Design for "easy to learn, hard to master" as two measurable targets:**
    a low floor (newcomers reach a satisfying result within a few sessions)
    and a high ceiling (scores keep rising late; a long skill chain where each
    step up in skill is still distinguishable). Difficulty modes can supply
    the floor and the ceiling, but the best games have both in one mode.
    Fit practice rates from data: learning curves differ by game and player.
12. **Make randomness feel fair, not just be fair.** Players read real
    streaks as rigged. Check streak odds with `streak_probability`; where
    streaks hurt (crits, drops), use pseudo-random distribution or pity, and
    state drop rates.
13. **Check perceived balance against measured balance** with real players
    (`references/playtest-template.md`). An option that is strong but doesn't
    feel it will be found later; one that feels strong but isn't needs
    feedback, not nerfs.
14. **Keep live economies stable and monetization honest.** Track a price
    index and faucet/sink balance; only proportional sinks stop open-ended
    inflation. Check pay-to-win at matched skill. Random paid rewards are
    linked to problem gambling: disclose odds, add pity, and flag heavy
    dependence on a few spenders as a risk, not a goal.
15. **Offer assist options for access, separate from difficulty.** Slow
    motion, auto-pause and aim assist help players with slower reactions most
    (see the time-mode results); let players choose them without penalty.
16. **Measure engagement directly** (replay, session length, churn after
    streaks) instead of assuming balance produces it.

## 5. Deliver

For each issue found, give: the evidence (numbers with intervals), the
proposed change, the expected effect computed with the formulas, and how to
verify it (games needed, metric to watch). Label which recommendations rest on
strong research agreement, which on the user's own data, and which on an
uncalibrated model or judgment.
