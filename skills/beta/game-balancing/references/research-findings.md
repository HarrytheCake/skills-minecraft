# What the research says about game balancing

Ranked from most to least agreement across studies. Use it to justify design
choices and to avoid over-claiming. Papers marked * were read only as abstracts
or summaries when this file was written; check them before quoting numbers.

## 1. Player balancing in multiplayer works (strong agreement)

Assisting the weaker player narrows score gaps and is rated more enjoyable, in
shooting, racing, dance and cycling games.

- Bateman et al. 2011, target assistance (area cursor, target gravity) cut score gaps; weaker players had more fun. https://doi.org/10.1145/1978942.1979287 *
- Vicencio-Moreira et al. 2015, FPS, n=30: balancing reduced score gaps even for large skill differences and was most enjoyed by both players, but stronger players still won more often. https://doi.org/10.1145/2702123.2702242
- Cechanowicz et al. 2014, racing: closer races and more lead changes; novices preferred every adaptation; experts still won most races. https://doi.org/10.1145/2658537.2658701 *
- Gerling et al. 2014, dance exergame: an explicit handicap lowered self-esteem and relatedness; hidden time/score balancing narrowed gaps without these costs. https://doi.org/10.1145/2556288.2556963
- Hwang et al. 2017, six-day study: fun and fairness stayed higher with balancing after players adapted. https://doi.org/10.1145/3064663.3064664 *
- Gutwin et al. 2016: aim assist did not slow skill learning over 14 sessions. https://doi.org/10.1145/2967934.2968101 *
- Gordon et al. 2026, review of handicapping interventions in online competitive games. https://doi.org/10.1145/3785476 *

Unresolved: hide or disclose the assistance? Baldwin et al. 2014 found that
awareness reduced the effect (https://doi.org/10.1145/2559206.2581285 *);
Depping et al. 2016 found disclosure did no harm
(https://doi.org/10.1145/2858036.2858156 *). Players value victories that still
feel earned, some agency, and mechanics that fit the core game (Gonçalves et
al. 2024, https://doi.org/10.1145/3613904.3642441 *).

Design rules: scale assistance to the skill gap; prefer subtle, in-fiction
mechanics over explicit handicaps; do not expect balancing to flip outcomes,
expect it to make games closer.

## 2. Avoid extreme mismatches (strong agreement)

- Klarkowski et al. 2016, Left 4 Dead 2, n=45: balanced beat both boredom and overload on positive affect, enjoyment, autonomy and presence; overload never beat balance. https://doi.org/10.1145/2858036.2858563
- Jin 2012: flow depends on skill–challenge fit; skilled players need more challenge. https://doi.org/10.1080/08838151.2012.678516 *
- Hagelbäck & Johansson 2009: even matches against an adaptive RTS AI were most enjoyed; an AI that visibly threw the game was least enjoyed. https://doi.org/10.1109/cig.2009.5286494 *
- Fong et al. 2014 meta-analysis (28 studies): moderate challenge–skill balance and flow relation. https://doi.org/10.1080/17439760.2014.967799 *

## 3. Give players control over difficulty (moderate agreement)

- Smeddinck et al. 2016: difficulty choices embedded in the game world raised autonomy over automatic DDA; enjoyment unchanged. https://doi.org/10.1145/2858036.2858574
- Ang & Mitchell 2019, n=84: choices integrated into mechanics and offered periodically worked best. https://doi.org/10.1145/3311350.3347165 *

## 4. Dynamic difficulty adjustment helps a little (moderate agreement)

- Ang & Mitchell 2017, Tetris, n=30: both DDA systems raised perceived challenge–skill balance. https://doi.org/10.1145/3116595.3116623
- Frommel et al. 2018, n=66: emotion-based DDA beat constant or rising difficulty on some experience measures. https://doi.org/10.1145/3242671.3242682
- Liu et al. 2020 meta-analysis, educational games: no clear overall effect of adaptivity (g=0.11, p=0.26). https://doi.org/10.1007/s11423-020-09791-4
- Fisher & Kulshreshth 2024: no DDA method clearly beat static difficulty in an FPS. https://doi.org/10.3390/virtualworlds3020012 *
- Denisova & Cairns 2015: telling players a game had adaptive AI raised immersion with no adaptation present. Control for expectations in playtests. https://doi.org/10.1145/2793107.2793109
- Constant & Levieux 2019: DDA made players overconfident about their chances. https://doi.org/10.1145/3290605.3300693 *

### AI Directors (Left 4 Dead and successors)

Valve's Left 4 Dead AI Director, described in a 2009 GDC talk (not a
peer-reviewed paper), paces threats by tracking player intensity and cycling
build-up, peak and relax. In research it appears mainly as a tool: Klarkowski
et al. 2016 used Left 4 Dead 2 with the Director on as the "balanced"
condition (above). Newer work builds directors with designer-set intensity
curves (Brazell & Robertson 2026) and compares directors in user studies
(Yu, Guzdial & Sturtevant 2024, which notes earlier director studies were
inconclusive). No controlled study has isolated the L4D Director's own effect
on players.

### Pac-Man: waves, roles and "interesting" opponents

- Arcade design (from Jamey Pittman's "Pac-Man Dossier", a fan reverse-engineering of the ROM, not a paper): ghosts alternate scatter (retreat to corners) and chase on a fixed timer. Level 1 runs scatter 7 s, chase 20 s, scatter 7, chase 20, scatter 5, chase 20, scatter 5, then chase indefinitely; from level 5 the first breathers drop to 5 s. Frightened time shrinks with level, and Blinky speeds up ("Cruise Elroy") as dots run out. Each ghost targets differently: Blinky Pac-Man's tile, Pinky 4 tiles ahead, Inky a vector doubled from Blinky, Clyde chases until within 8 tiles then retreats.
- Yannakakis & Hallam 2004: neuro-evolved ghosts that played near-optimally made the game less interesting; they proposed an interest metric from challenge, behaviour diversity and spatial diversity, weighted 1:2:3. https://doi.org/10.7551/mitpress/3122.003.0062 *
- Yannakakis & Hallam 2007: on-line learning ghosts raised and held that interest; the measure was tested against human judgments. https://doi.org/10.1080/08839510701527580 *
- Beume et al. 2008: compared human fun ratings with the interest metric and an interaction-time flow measure in Pac-Man. https://doi.org/10.1109/cec.2008.4631264 *
- Sombat et al. 2012: human players showed measurable preferences between Ms Pac-Man ghost teams. https://doi.org/10.1109/cig.2012.6374180 *

### Resource economies (4X, RTS, city-builders, survival)

No peer-reviewed balancing study of Stellaris or Frostpunk turned up; the
research treats economies in general. Its shared model: resources flow
through sources, drains and converters, and feedback loops decide whether a
lead snowballs (positive feedback) or shrinks (negative feedback).

- Dormans 2011, Machinations: diagram resource flows and simulate them to balance a game before it is built. https://doi.org/10.1609/aiide.v7i3.12477 *
- Klint & van Rozen 2013, Micro-Machinations: a formal language for game economies. https://doi.org/10.1007/978-3-319-02654-1_3 *
- Aghabeigi et al. 2012: an economy model built with an RTS studio to tune parameters by simulation. https://doi.org/10.1109/igic.2012.6329860 *
- Rogers et al. 2023: economy complexity affects perceived difficulty in a city-builder; evolutionary algorithms can target a complexity level. https://doi.org/10.1109/tg.2023.3238163 *
- Rupp & Eckert 2024, GEEvo: generate and balance graph-based economies by simulation. https://doi.org/10.1109/cec60901.2024.10612054 *

### Incremental / idle games (Antimatter Dimensions, Cookie Clicker)

The progression math is practitioner knowledge, mostly from Anthony
Pecorella's "Math of Idle Games" (Kongregate, 2016-17): costs grow
exponentially (base * rate^owned, rate ~1.07-1.15) while production grows
linearly or polynomially, so each purchase takes longer; chained generators
approach but never reach exponential growth; milestone multipliers and
prestige resets restore the pace, with square-root or log prestige formulas.
Antimatter Dimensions fits this exactly: each dimension produces the one
below, every 10 bought doubles production and raises the price, and the first
prestige ("Infinity") sits at ~1.8e308, the double-precision limit.

Academic work is mostly about why people play, not the numbers:
- Alharthi et al. 2018: taxonomy of 66 idle games; play shifts from acting to planning. https://doi.org/10.1145/3173574.3174195 *
- Spiel et al. 2019: interviews with six idle-game designers. https://doi.org/10.1145/3311350.3347180 *
- Cutting et al. 2019, N=1,972 Neko Atsume players: engagement in waiting games looks like habit. https://doi.org/10.1016/j.ijhcs.2018.09.006 *
- Demaine et al. 2019: optimal Cookie Clicker play involves NP-hard choices, so "best purchase" heuristics are approximations. https://doi.org/10.1007/s00373-019-02093-4 *
- Deterding et al. 2022: predictive processing may explain why both low-challenge idle games and high-challenge games appeal. https://doi.org/10.3389/fpsyg.2022.924953 *

### Skill, chance and human limits as inputs

- Jaffe et al. 2012, restricted play: compare win rates when an agent is barred from an option; the drop measures how much that option matters (see section 5).
- Erdmann 2009: how much chance decides outcomes depends on the skill of the players compared, so measure it for your actual player range. https://doi.org/10.3233/icg-2009-32402 *
- Gilbert & Wells 2019: define luck as the outcome variation not explained by differences in effective skill across a player population. https://doi.org/10.1515/jqas-2018-0103 *
- Duersch et al. 2020: methods for measuring skill versus chance in games. https://doi.org/10.1016/j.euroecorev.2020.103472 *
- Hick 1952 (choice reaction time grows with log2 of the number of options) https://doi.org/10.1080/17470215208416600 and Fitts 1954 (aiming time grows with log2 of distance/width) https://doi.org/10.1037/h0055392: the classic laws for turning reaction windows and target sizes into success probabilities. Fit their constants to your own players.
- Heitz 2014, review of the speed-accuracy trade-off: given more time, people decide more accurately, up to a ceiling. This is the basis for modelling pause and slow motion as raising decision quality toward the player's no-pressure ceiling. https://doi.org/10.3389/fnins.2014.00150 *

### Learning curves, mastery and depth

"Easy to learn, difficult to master" is a designer maxim (often called
Bushnell's Law, after Atari's founder), not a research finding. Research does
supply the pieces needed to measure it:

- Newell & Rosenbloom 1981: performance improves with practice following a power law, fast at first and slower later. https://doi.org/10.4324/9780203728178-6 *
- Heathcote et al. 2000: individual learning curves are often better fitted by an exponential; averaging many players makes curves look like power laws. Fit both. https://doi.org/10.3758/bf03212979 *
- Gaschler et al. 2014, 1,383 chess players over 10+ years: exponential-type curves described and predicted performance better than power curves. https://doi.org/10.3389/fpsyg.2014.00923 *
- Stafford & Dewar 2014, N=854,064 players of an online game: lawful practice-performance relations; spaced practice helped, and players who explored more early performed better later. https://doi.org/10.1177/0956797613511466 *
- Huang et al. 2013, 3 million+ Halo players: skill change in early matches predicted future skill. Early learning rate is a useful telemetry signal. https://doi.org/10.1145/2470654.2470753 *
- Aung et al. 2018, MOBA: new players' learning rate explained much of their end-of-season performance. https://doi.org/10.1109/cig.2018.8490431 *
- Gray & Banerjee 2021, Tetris: expertise grows through discovering new techniques, with plateaus between, not by practice alone. Games with a high ceiling need techniques to discover. https://doi.org/10.1111/tops.12575 *
- Lantz, Isaksen, Jaffe, Nealen & Togelius 2017, "Depth in strategic games" (AAAI workshop): depth as a game's capacity to reward ever more problem-solving effort, measured with agents given increasing resources (a long "skill chain"). *
- Liu et al. 2017: estimating skill-depth with game-playing agents of different strengths and evolving game parameters to increase it. https://doi.org/10.1109/cec.2017.7969583 *
- Horn et al. 2017: eliciting a game's skill chain (which skills build on which) from players. https://doi.org/10.1145/3116595.3116640 *

### Randomness, streaks and perceived fairness

- Tversky & Kahneman 1971: people expect short random sequences to look "balanced", so real streaks feel rigged. https://doi.org/10.1037/h0031322 *
- Kou et al. 2018, League of Legends player discussions: players build theories about win/loss streaks and suspect the matchmaker of creating them. https://doi.org/10.1145/3173574.3174152 *
- Temsiririrkkul et al. 2014: sequences deliberately biased away from long streaks were judged more natural by players than true random ones. https://doi.org/10.1109/gem.2014.7048078 *
- Zhang et al. 2021, collectable card games: randomness before a decision (card draws) and after it (random effects) affect satisfaction differently. https://doi.org/10.1109/cog52621.2021.9619020 *
- Design practice (not research): Dota 2's pseudo-random distribution and gacha pity systems cap bad streaks while keeping the average rate.

### Live-service economies and monetization

- Fuchs & Thurner 2014, MMO Pardus: wealth inequality in a virtual world resembled Western countries' (Gini close to real-world values). https://doi.org/10.1371/journal.pone.0103503 *
- Scholten et al. 2019, Old School RuneScape: methods for tracking inflation and price volatility across thousands of items. https://doi.org/10.1109/cig.2019.8847969 *
- Hogan-Hennessy et al. 2022 (preprint, arXiv 2210.07970), Old School RuneScape: a transaction tax barely changed trade volume, and an item sink fed luxury-good price inflation without reducing trade. Sinks have side effects. *
- Zendle & Cairns 2018, n=7,422 gamers: spending on loot boxes was linked to problem-gambling severity (η² = 0.054), more strongly than other in-game spending. A later correction removed one unrelated sentence of the conclusions. https://doi.org/10.1371/journal.pone.0206767 *
- Xiao et al. 2022, n=879 players in China: only weak correlations between loot box spending and gambling there; players' views on probability disclosures and pity timers are reported. https://doi.org/10.1007/s10899-022-10148-0 *

Design implications: track a price index and the faucet/sink balance from
launch; a share-based sink (taxes on holdings or trades) is what stops
open-ended inflation; disclose drop rates; prefer pity and duplicate
protection; check pay-to-win at matched skill; treat dependence on a few big
spenders, especially with random paid rewards, as an ethical risk.

### Teams, ratings and asymmetric games

- Glickman 1999 (Glicko): ratings with uncertainty that grows when players are inactive. https://doi.org/10.1111/1467-9876.00159 *
- TrueSkill (Herbrich, Minka & Graepel, NeurIPS 2006) extends this to teams and free-for-all; the toolkit uses simpler Elo team aggregation.
- Beau & Bakkes 2016 (section 5) on balancing asymmetric games by simulation.

## 5. Simulation finds imbalances cheaply (moderate agreement)

- Volz et al. 2016: multi-objective evolution balanced Top Trumps decks. https://doi.org/10.1145/2908812.2908913 *
- Jaffe et al. 2012: restricted-play agents measure how much a strategy dominates. https://doi.org/10.1609/aiide.v8i1.12513 *
- Beau & Bakkes 2016: Monte Carlo simulation to balance asymmetric games. https://doi.org/10.1109/CIG.2016.7860432 *
- Hernández et al. 2020: optimise toward a designer-drawn target metagame. https://doi.org/10.1109/cog47356.2020.9231762 *
- Pfau et al. 2020: agents trained on player data stand in for populations. https://doi.org/10.1109/cog47356.2020.9231958 *
- Rupp et al. 2024: human check; agent-balanced levels felt more balanced in most, not all, scenarios. https://doi.org/10.1109/cog60054.2024.10645642 *

Agreed limitation: agent-measured balance is not player-perceived balance.
Validate with humans.

## 6. A single "sweet spot" difficulty is contested (low agreement)

- Lomas et al. 2013, ~80,000 sessions: easier always meant longer play, no inverted-U; most engaging designs taught slowest. https://doi.org/10.1145/2470654.2470668
- Cutting et al. 2023, preregistered, n=311: easy/balanced/hard AI opponents gave no difference in enjoyment or voluntary replay. https://doi.org/10.1098/rsos.220274
- Deterding & Cutting 2023, n=309: the draw condition felt most balanced but did not change behaviour. https://doi.org/10.1145/3611065 *
- Caroux & Pujol 2023 meta-analysis (37 studies): difficulty had no significant effect on enjoyment. https://doi.org/10.1080/10447318.2023.2210880
- Lomas et al. 2017: novelty, suspense and choice may carry the motivation attributed to difficulty. https://doi.org/10.1145/3025453.3025638 *

Implication: treat any target success rate as a band, not a point; measure
engagement directly instead of assuming a 50% win rate maximises it.

## 7. Fair matchmaking and retention (weak evidence)

- Chen et al. 2017 (EA): churn rose after loss streaks; engagement-optimised matchmaking beat skill matching by about 0.7% per round in simulation. https://doi.org/10.1145/3038912.3052559
