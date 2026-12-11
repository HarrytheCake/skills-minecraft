# Playtest template: measuring perceived balance

Simulations say what the numbers do; playtests say what players feel. Use
this template to check that a balance change helps the people it is meant
for. Functions named here are in `scripts/balance_tools.py`.

## 1. Decide the question and the comparison

- One change at a time, or a clearly labelled bundle.
- **Within subjects** (everyone plays both versions, order counterbalanced)
  needs fewer players; **between groups** avoids carry-over (learning the
  game in version A makes B look easier). Use between groups for anything
  about first impressions or onboarding.
- Size the test before running it:
  - rates (win rate, completion, day-7 return): `ab_sample_size_proportions(p1, p2)`
    e.g. detecting 50% -> 55% needs ~1,565 players per group;
  - questionnaire scores: `ab_sample_size_means(d)`; a medium effect
    (d = 0.5) needs ~64 per group, or ~34 total within subjects.
  - Small lab playtests (8-20 players) find usability and "feel" problems;
    they cannot confirm small balance differences. Say so in the report.

## 2. Measure three layers

| Layer | What | Tools |
|---|---|---|
| Behaviour | wins, deaths, time to clear, retries, quits, voluntary replay, session length | telemetry; `wilson_interval`, `two_proportion_test`, `fit_logistic`, `churn_by_streak` |
| Perception of balance | per option: "X feels too strong / too weak / fair" (7-point); overall fairness; perceived difficulty | `likert_summary`, `perceived_vs_measured` |
| Experience | challenge, competence, autonomy, enjoyment | validated questionnaires below |

Validated questionnaires (use as published; don't edit items):
- **CORGIS** — perceived challenge, with performative, emotional, cognitive and decision-making challenge subscales. Denisova et al. 2020, https://doi.org/10.1016/j.ijhcs.2019.102383
- **PENS** — competence, autonomy, relatedness, presence, intuitive controls (self-determination theory). Ryan, Rigby & Przybylski 2006, https://doi.org/10.1007/s11031-006-9051-8
- **PXI** — player experience at the level of game design (e.g. challenge, ease of control, goals and rules) and psychological outcomes. Abeele et al. 2020, https://doi.org/10.1016/j.ijhcs.2019.102370
- **IMI interest/enjoyment** subscale, used in several difficulty studies (Cutting et al. 2023).

## 3. Protocol rules

- **Don't tell players what changed, or that the game adapts.** Telling
  players a game has adaptive AI raised immersion with nothing adapting
  (Denisova & Cairns 2015, see research-findings.md). Describe all versions
  identically.
- Counterbalance order (half A-then-B, half B-then-A).
- Collect questionnaires right after each version, before discussion.
- Record skill (rank, hours played, or a short skill test), so effects can be
  checked by skill band; balance that helps novices can annoy experts.
- For multiplayer, compare matched skill brackets only.
- Pre-register the main comparison (even just in a team doc) to avoid
  picking whichever metric happened to move.

## 4. Analyse

1. Behaviour: rates with intervals (`wilson_interval`), differences with
   `two_proportion_test`; learning effects with `fit_learning_curve`.
2. Perception vs measurement: `perceived_vs_measured({option: (mean "too
   strong" rating, measured win rate)})`. The top mismatches are the
   interesting ones:
   - feels strong, isn't: visible, frustrating or poorly communicated
     (fix feedback, counterplay visibility);
   - is strong, doesn't feel it: a hidden dominant option that players will
     find later (fix numbers before the community does).
3. Experience scores: compare means with intervals; report effect sizes.
4. Report what is established (with n and intervals) separately from
   impressions and quotes.

## 5. Report template

- Question and versions compared
- Players: n, skill mix, design (within/between), order counterbalancing
- Behaviour results (rates, intervals, tests)
- Perceived balance (per option; mismatches with measured)
- Experience questionnaires (means, intervals)
- What changes next, and what the next test needs to confirm
