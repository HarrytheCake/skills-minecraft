"""Reusable game-balancing formulas.

Standard library only (Python 3.8+). Import it, or run it from the command line:

    python balance_tools.py winrate 540 1000
    python balance_tools.py elo 1600 1400
    python balance_tools.py ttk --hp 250 --armor 0.2 --dps 60
    python balance_tools.py matrix matrix.csv
    python balance_tools.py dda --target 0.6 --results 1,1,0,1,1,1,0,1 --difficulty 5

Every function says where its formula comes from: "standard" means common
game-design or statistics practice, "research" names the study it follows.
"""
from __future__ import annotations

import argparse
import csv
import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# 1. Win rates and whether an imbalance is real (standard statistics)
# ---------------------------------------------------------------------------

def wilson_interval(wins: int, games: int, z: float = 1.96) -> Tuple[float, float, float]:
    """Win rate with a Wilson score confidence interval (default 95%).

    Use it before calling a faction/hero/deck over- or under-powered: a 54%
    win rate over 200 games is not distinguishable from 50%.
    Returns (rate, low, high).
    """
    if games <= 0:
        raise ValueError("games must be > 0")
    p = wins / games
    denom = 1 + z * z / games
    centre = (p + z * z / (2 * games)) / denom
    half = z * math.sqrt(p * (1 - p) / games + z * z / (4 * games * games)) / denom
    return p, max(0.0, centre - half), min(1.0, centre + half)


def is_imbalanced(wins: int, games: int, target: float = 0.5, tolerance: float = 0.02,
                  z: float = 1.96) -> str:
    """Classify a win rate against a target band (target +/- tolerance).

    'over' / 'under' only when the whole confidence interval is outside the band;
    'leaning over' / 'leaning under' when the interval excludes the target but
    still overlaps the band; 'balanced' when the whole interval is inside the
    band; otherwise 'need more data'.
    """
    _, lo, hi = wilson_interval(wins, games, z)
    if lo > target + tolerance:
        return "over"
    if hi < target - tolerance:
        return "under"
    if lo >= target - tolerance and hi <= target + tolerance:
        return "balanced"
    if lo > target:
        return "leaning over"
    if hi < target:
        return "leaning under"
    return "need more data"


def games_needed(margin: float, p: float = 0.5, z: float = 1.96) -> int:
    """Games needed so the 95% interval half-width is about `margin`.

    e.g. games_needed(0.02) -> ~2401 games to resolve +/-2 percentage points.
    """
    return math.ceil(z * z * p * (1 - p) / (margin * margin))


def first_player_advantage(first_wins: int, games: int) -> Tuple[float, float, float]:
    """Win rate of whoever moves first, with its interval (Beau & Bakkes 2016
    note that symmetric games can still favour the first player)."""
    return wilson_interval(first_wins, games)

# ---------------------------------------------------------------------------
# 2. Skill, expected outcome, matchmaking (standard: Elo)
# ---------------------------------------------------------------------------

def elo_expected(rating_a: float, rating_b: float, scale: float = 400.0) -> float:
    """Expected score of A against B: 1 / (1 + 10^((Rb - Ra) / scale))."""
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / scale))


def elo_update(rating: float, expected: float, actual: float, k: float = 24.0) -> float:
    """New rating after a game; actual is 1 win, 0.5 draw, 0 loss."""
    return rating + k * (actual - expected)


def rating_gap_for_win_prob(p: float, scale: float = 400.0) -> float:
    """Rating gap that gives the stronger side win probability p.

    Use it to turn a design target ("the boss should beat a new player 70% of
    the time") into a rating or difficulty offset.
    """
    if not 0 < p < 1:
        raise ValueError("p must be in (0, 1)")
    return scale * math.log10(p / (1 - p))

# ---------------------------------------------------------------------------
# 3. Difficulty modelling and DDA (research: Allart 2017 and Constant &
#    Levieux 2019 model failure probability with logistic regression; the
#    controller is standard practice)
# ---------------------------------------------------------------------------

def logistic(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def success_probability(skill: float, difficulty: float, slope: float = 1.0) -> float:
    """P(success) = sigmoid(slope * (skill - difficulty)).

    The one-parameter logistic (Rasch / item-response) form. With skill and
    difficulty on the same scale, skill == difficulty gives 50%.
    """
    return logistic(slope * (skill - difficulty))


def difficulty_for_target(skill: float, target_success: float, slope: float = 1.0) -> float:
    """Difficulty that gives the target success rate for this skill level."""
    if not 0 < target_success < 1:
        raise ValueError("target_success must be in (0, 1)")
    return skill - math.log(target_success / (1 - target_success)) / slope


def fit_logistic(xs: Sequence[float], ys: Sequence[int], lr: float = 0.1,
                 steps: int = 5000) -> Tuple[float, float]:
    """Fit P(success) = sigmoid(a + b*x) by gradient ascent on log-likelihood.

    xs: a difficulty parameter per attempt (enemy HP, timer, level number...).
    ys: 1 success, 0 failure. Returns (a, b). For many parameters or proper
    standard errors, use statsmodels instead.
    """
    a = b = 0.0
    n = len(xs)
    mean = sum(xs) / n
    sd = (sum((x - mean) ** 2 for x in xs) / n) ** 0.5 or 1.0
    zs = [(x - mean) / sd for x in xs]
    for _ in range(steps):
        ga = gb = 0.0
        for z, y in zip(zs, ys):
            err = y - logistic(a + b * z)
            ga += err
            gb += err * z
        a += lr * ga / n
        b += lr * gb / n
    # convert back to the original scale of x
    return a - b * mean / sd, b / sd


def dda_step(difficulty: float, recent_results: Sequence[int], target_success: float = 0.6,
             gain: float = 1.0, min_d: float = float("-inf"), max_d: float = float("inf"),
             deadband: float = 0.05) -> float:
    """One step of a proportional DDA controller.

    d_new = d + gain * (observed_success - target), clamped, with a deadband so
    difficulty does not jitter. Research cautions (see references): keep the
    adjustment unobtrusive and avoid visibly throwing the game (Hagelbäck 2009);
    exact targeting of one success rate has weak evidence of raising enjoyment
    (Cutting 2023; Caroux 2023), so treat the target as a band.
    """
    if not recent_results:
        return difficulty
    observed = sum(recent_results) / len(recent_results)
    error = observed - target_success
    if abs(error) < deadband:
        return difficulty
    return min(max_d, max(min_d, difficulty + gain * error))

class IntensityDirector:
    """Pacing director in the style of Left 4 Dead's AI Director.

    Valve described (Booth, GDC 2009 talk, not a peer-reviewed paper) a loop
    that tracks each player's "intensity", raised by damage taken, nearby
    kills and incapacitation and decaying over time, and cycles through
    BUILD_UP (spawn freely) -> PEAK (intensity hit the cap: stop adding
    threats) -> RELAX (fewer spawns for a while) -> BUILD_UP. This class is a
    minimal, tunable version of that loop; the parameter values are
    placeholders to tune by playtesting.
    """

    def __init__(self, peak: float = 100.0, decay_per_sec: float = 5.0,
                 relax_seconds: float = 30.0, peak_hold_seconds: float = 5.0):
        self.peak, self.decay = peak, decay_per_sec
        self.relax_seconds, self.peak_hold = relax_seconds, peak_hold_seconds
        self.intensity, self.state, self.timer = 0.0, "BUILD_UP", 0.0

    def add_event(self, amount: float) -> None:
        """Raise intensity, e.g. damage taken, a nearby kill, a special attack."""
        self.intensity = min(self.peak, self.intensity + amount)

    def tick(self, dt: float) -> str:
        """Advance time; returns the state, which tells spawning what to do."""
        reached_peak = self.intensity >= self.peak
        self.intensity = max(0.0, self.intensity - self.decay * dt)
        self.timer += dt
        if self.state == "BUILD_UP" and reached_peak:
            self.state, self.timer = "PEAK", 0.0
        elif self.state == "PEAK" and self.timer >= self.peak_hold:
            self.state, self.timer = "RELAX", 0.0
        elif self.state == "RELAX" and self.timer >= self.relax_seconds and self.intensity < self.peak * 0.25:
            self.state, self.timer = "BUILD_UP", 0.0
        return self.state

    def spawn_multiplier(self) -> float:
        """1.0 in build-up, 0 at peak, 0.2 while relaxing (placeholders)."""
        return {"BUILD_UP": 1.0, "PEAK": 0.0, "RELAX": 0.2}[self.state]

PACMAN_WAVES = {
    # (mode, seconds) per level band, from Jamey Pittman's "Pac-Man Dossier"
    # (fan reverse-engineering of the 1980 arcade ROM). None = indefinite.
    "level_1": [("scatter", 7), ("chase", 20), ("scatter", 7), ("chase", 20),
                ("scatter", 5), ("chase", 20), ("scatter", 5), ("chase", None)],
    "levels_2_4": [("scatter", 7), ("chase", 20), ("scatter", 7), ("chase", 20),
                   ("scatter", 5), ("chase", 1033), ("scatter", 1 / 60), ("chase", None)],
    "level_5_plus": [("scatter", 5), ("chase", 20), ("scatter", 5), ("chase", 20),
                     ("scatter", 5), ("chase", 1037), ("scatter", 1 / 60), ("chase", None)],
}


class WaveSchedule:
    """Scripted attack/rest waves, like Pac-Man's scatter/chase timer.

    Enemies alternate between pressure ("chase") and a breather ("scatter"),
    with breathers shrinking as levels rise, which is a difficulty curve built
    into time rather than enemy stats. In Pac-Man the timer pauses during
    frightened mode and resets on death or a new level.
    Unlike IntensityDirector, it does not react to the player.
    """

    def __init__(self, phases=None):
        self.phases = phases or PACMAN_WAVES["level_1"]
        self.reset()

    def reset(self) -> None:
        self.index, self.elapsed, self.paused = 0, 0.0, False

    def tick(self, dt: float) -> str:
        if not self.paused:
            self.elapsed += dt
            mode, dur = self.phases[self.index]
            while dur is not None and self.elapsed >= dur and self.index < len(self.phases) - 1:
                self.elapsed -= dur
                self.index += 1
                mode, dur = self.phases[self.index]
        return self.phases[self.index][0]

    def rest_fraction(self, horizon: float) -> float:
        """Share of the first `horizon` seconds spent in the breather mode."""
        t = rest = 0.0
        for mode, dur in self.phases:
            d = horizon - t if dur is None else min(dur, horizon - t)
            if mode != "chase":
                rest += d
            t += d
            if t >= horizon:
                break
        return rest / horizon


def interest_metric(kill_steps: Sequence[float], visit_counts_per_game: Sequence[Sequence[int]],
                    t_min: float, t_max: float, weights=(1.0, 2.0, 3.0),
                    exponents=(1.0, 1.0, 1.0)) -> Dict[str, float]:
    """Opponent "interest" in the style of Yannakakis & Hallam (2004, 2007).

    Their predator/prey metric (built on Pac-Man) combines:
      T  challenge: high when opponents kill the player neither almost never
         nor almost immediately: (1 - mean(t)/max(t))^p1
      S  behaviour diversity: spread of time-to-kill across games,
         std(t) / sigma_max, sigma_max = 0.5*sqrt(N/(N-1))*(t_max - t_min)
      H  spatial diversity: normalised entropy of the cells opponents visit,
         averaged over games
      I = (w1*T + w2*S + w3*H) / (w1 + w2 + w3), weights 1, 2, 3 in the paper.
    This is a reconstruction: check the original paper for its exact
    exponents before relying on absolute values. Their key finding was that
    near-optimal opponents score low because the game becomes predictable.

    kill_steps: steps (or seconds) until the player was caught, one per game.
    visit_counts_per_game: for each game, visit counts per map cell by the
    opponents. t_min/t_max: shortest and longest possible game length.
    """
    n = len(kill_steps)
    if n < 2:
        raise ValueError("need at least two games")
    mean_t = sum(kill_steps) / n
    T = max(0.0, 1 - mean_t / max(kill_steps)) ** exponents[0]
    sd = (sum((x - mean_t) ** 2 for x in kill_steps) / (n - 1)) ** 0.5
    sigma_max = 0.5 * math.sqrt(n / (n - 1)) * (t_max - t_min)
    S = min(1.0, sd / sigma_max) ** exponents[1] if sigma_max > 0 else 0.0
    hs = []
    for counts in visit_counts_per_game:
        total = sum(counts)
        cells = len(counts)
        if total == 0 or cells < 2:
            hs.append(0.0)
            continue
        ent = -sum((c / total) * math.log(c / total) for c in counts if c > 0)
        hs.append((ent / math.log(cells)) ** exponents[2])
    H = sum(hs) / len(hs)
    w1, w2, w3 = weights
    return {"T": T, "S": S, "H": H, "I": (w1 * T + w2 * S + w3 * H) / (w1 + w2 + w3)}

# ---------------------------------------------------------------------------
# 4. Combat and economy math (standard practice, e.g. Schreiber & Romero,
#    "Game Balance", 2021)
# ---------------------------------------------------------------------------

def effective_hp(hp: float, armor_reduction: float = 0.0, shield: float = 0.0) -> float:
    """HP needed to kill through percentage damage reduction: (hp+shield)/(1-r)."""
    if not 0 <= armor_reduction < 1:
        raise ValueError("armor_reduction must be in [0, 1)")
    return (hp + shield) / (1 - armor_reduction)


def armor_to_reduction(armor: float, k: float = 100.0) -> float:
    """Diminishing-returns armor: reduction = armor / (armor + k)."""
    return armor / (armor + k)


def dps(damage: float, attacks_per_sec: float, crit_chance: float = 0.0,
        crit_mult: float = 1.0, accuracy: float = 1.0) -> float:
    """Expected damage per second."""
    return damage * attacks_per_sec * accuracy * (1 + crit_chance * (crit_mult - 1))


def time_to_kill(ehp: float, dps_value: float) -> float:
    return math.inf if dps_value <= 0 else ehp / dps_value


def duel_winner(ehp_a: float, dps_a: float, ehp_b: float, dps_b: float) -> Tuple[str, float]:
    """Who wins a straight duel: compare each side's time to kill the other.

    Returns (winner, ratio) where ratio = slower TTK / faster TTK (1.0 = even).
    """
    ttk_on_b = time_to_kill(ehp_b, dps_a)
    ttk_on_a = time_to_kill(ehp_a, dps_b)
    if math.isclose(ttk_on_a, ttk_on_b):
        return "draw", 1.0
    if ttk_on_b < ttk_on_a:
        return "A", ttk_on_a / ttk_on_b
    return "B", ttk_on_b / ttk_on_a


def lanchester_square(n_a: float, power_a: float, n_b: float, power_b: float) -> float:
    """Lanchester's square law for ranged group fights.

    Fighting strength = power * n^2. Returns A's strength / B's strength
    (>1 means A wins). Shows why unit count scales quadratically.
    """
    return (power_a * n_a ** 2) / (power_b * n_b ** 2)


def power_curve_cost(power: float, base: float = 1.0, exponent: float = 1.0,
                     offset: float = 0.0) -> float:
    """Cost implied by a power curve: cost = base * power^exponent + offset.

    exponent > 1 makes high-power items cost more than linearly.
    """
    return base * power ** exponent + offset


def value_per_cost(items: Dict[str, Tuple[float, float]]) -> List[Tuple[str, float]]:
    """Rank items by value/cost; outliers are balance suspects.

    items: {name: (value, cost)}. Returns [(name, ratio)] sorted high to low.
    """
    return sorted(((n, v / c) for n, (v, c) in items.items()), key=lambda t: -t[1])


def outliers(values: Dict[str, float], z_cut: float = 2.0) -> Dict[str, float]:
    """Entries whose z-score exceeds z_cut (e.g. value/cost or pick rates)."""
    xs = list(values.values())
    m = sum(xs) / len(xs)
    sd = (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5 or 1.0
    return {k: (v - m) / sd for k, v in values.items() if abs(v - m) / sd > z_cut}

# ---------------------------------------------------------------------------
# 4b. Resource economies: 4X, RTS, city-builder and survival (standard
#     practice; research framing from Dormans 2011 "Machinations": sources,
#     drains, converters and feedback loops)
# ---------------------------------------------------------------------------

def runway(stock: float, income_per_tick: float, upkeep_per_tick: float) -> float:
    """Ticks until a stockpile runs out (Frostpunk coal, Stellaris energy).

    inf when income covers upkeep. The core number in survival economies.
    """
    deficit = upkeep_per_tick - income_per_tick
    return math.inf if deficit <= 0 else stock / deficit


def payback_time(cost: float, added_income_per_tick: float, upkeep_per_tick: float = 0.0) -> float:
    """Ticks for an investment (mine, district, worker) to repay its cost."""
    net = added_income_per_tick - upkeep_per_tick
    return math.inf if net <= 0 else cost / net


def simulate_economy(stocks: Dict[str, float], buildings: Dict[str, int],
                     recipes: Dict[str, Tuple[Dict[str, float], Dict[str, float]]],
                     ticks: int, events=None) -> List[Dict[str, float]]:
    """Machinations-style flow simulation.

    recipes[name] = (inputs per building per tick, outputs per building per
    tick). A building with no inputs is a source; no outputs is a drain (e.g.
    upkeep); both is a converter. Buildings that lack inputs stall that tick
    (scaled down proportionally). events: optional function(tick, stocks,
    buildings) for build orders, weather, events. Returns stock history.
    """
    history = []
    for t in range(ticks):
        if events:
            events(t, stocks, buildings)
        for name, count in buildings.items():
            ins, outs = recipes[name]
            need = {r: q * count for r, q in ins.items()}
            frac = 1.0
            for r, q in need.items():
                if q > 0:
                    frac = min(frac, max(0.0, stocks.get(r, 0.0)) / q)
            for r, q in need.items():
                stocks[r] = stocks.get(r, 0.0) - q * frac
            for r, q in outs.items():
                stocks[r] = stocks.get(r, 0.0) + q * count * frac
        history.append(dict(stocks))
    return history


def snowball_ratio(leader_income: Sequence[float], trailer_income: Sequence[float]) -> List[float]:
    """Leader/trailer income ratio over time. A rising ratio means positive
    feedback (rich get richer, e.g. 4X expansion); flat or falling means
    negative feedback (catch-up, upkeep, empire-size penalties) is working."""
    return [a / b if b else math.inf for a, b in zip(leader_income, trailer_income)]

# ---------------------------------------------------------------------------
# 4c. Incremental / idle games (standard practice: Pecorella, "The Math of
#     Idle Games", Kongregate 2016-17; Antimatter Dimensions follows the
#     same pattern)
# ---------------------------------------------------------------------------

def idle_next_cost(base: float, rate: float, owned: int) -> float:
    """cost_next = base * rate^owned (rate ~1.07-1.15 is common)."""
    return base * rate ** owned


def idle_bulk_cost(base: float, rate: float, owned: int, n: int) -> float:
    """Cost of buying n more: base * rate^owned * (rate^n - 1) / (rate - 1)."""
    return base * rate ** owned * (rate ** n - 1) / (rate - 1)


def idle_max_affordable(base: float, rate: float, owned: int, currency: float) -> int:
    """How many you can buy: floor(log_rate(currency*(rate-1)/(base*rate^owned) + 1))."""
    return int(math.floor(math.log(currency * (rate - 1) / (base * rate ** owned) + 1, rate)))


def tiered_cost(base: float, step: float, owned: int, per_tier: int = 10) -> float:
    """Price that jumps every `per_tier` purchases: base * step^floor(owned/per_tier).

    Antimatter Dimensions prices dimensions this way (each block of 10 costs
    more; community docs list x1e3 for the 1st dimension up to x1e15 for the
    8th in early versions), paired with tier_multiplier for the bonus per 10.
    """
    return base * step ** (owned // per_tier)


def tier_multiplier(owned: int, per_tier: int = 10, mult: float = 2.0) -> float:
    """Production bonus per completed tier (Antimatter Dimensions: x2 per 10
    bought; AdVenture Capitalist doubles at milestones such as 25, 50)."""
    return mult ** (owned // per_tier)


def generator_chain(counts: Sequence[float], rates: Sequence[float], ticks: int,
                    dt: float = 1.0) -> List[float]:
    """Chained producers: tier k produces tier k-1; tier 0 produces currency.

    The Antimatter Dimensions structure (8th makes 7th ... 1st makes
    antimatter). With n tiers, currency grows like t^n / n!: polynomial,
    approaching exponential as tiers are added, so exponential costs still
    win in the end. Returns the currency history.
    """
    c = list(counts)
    currency, hist = 0.0, []
    for _ in range(ticks):
        currency += c[0] * rates[0] * dt
        for k in range(1, len(c)):
            c[k - 1] += c[k] * rates[k] * dt
        hist.append(currency)
    return hist


def time_to_afford(cost: float, currency: float, income_per_sec: float) -> float:
    """Seconds of waiting for the next purchase: the idle-game pacing number."""
    if currency >= cost:
        return 0.0
    return math.inf if income_per_sec <= 0 else (cost - currency) / income_per_sec


def best_purchase(options: Dict[str, Tuple[float, float]], income_per_sec: float) -> List[Tuple[str, float]]:
    """Rank purchases by cost + payback (Pecorella's purchase-efficiency idea).

    options: {name: (cost, added_income_per_sec)}. Score = cost/income +
    cost/added_income: lower is better. Use it to check that no single
    generator dominates the whole curve.
    """
    scored = []
    for n, (cost, gain) in options.items():
        score = (cost / income_per_sec if income_per_sec > 0 else math.inf) + (cost / gain if gain > 0 else math.inf)
        scored.append((n, score))
    return sorted(scored, key=lambda t: t[1])


def prestige_gain(lifetime_earned: float, scale: float, exponent: float = 0.5,
                  coefficient: float = 1.0) -> float:
    """Prestige currency = coefficient * (lifetime_earned / scale)^exponent.

    exponent 0.5 is the square-root form Pecorella describes: resetting at the
    same point gives no new prestige, so each run must go further. A log form
    (see prestige_gain_log) is the other common choice; Antimatter Dimensions'
    Infinity at 1.8e308 (the double-precision limit) and its log-based layers
    are examples.
    """
    return coefficient * (lifetime_earned / scale) ** exponent


def prestige_gain_log(log10_earned: float, log10_threshold: float, divisor: float) -> float:
    """Log-scaled prestige: 10^((log10(earned) - log10(threshold)) / divisor).

    Takes log10 values because idle-game numbers pass the double-precision
    limit (~1.8e308, the exact point where Antimatter Dimensions forces its
    first reset, "Infinity"). Keep big currencies in log space, or use a
    big-number library such as break_infinity.js / Python's decimal.
    """
    if log10_earned < log10_threshold:
        return 0.0
    return 10 ** ((log10_earned - log10_threshold) / divisor)


DOUBLE_LIMIT_LOG10 = math.log10(1.7976931348623157e308)  # ~308.25

# ---------------------------------------------------------------------------
# 5. Metagame / matchup matrices (research: Jaffe 2012 restricted play;
#    Hernández 2020 metagame autobalancing)
# ---------------------------------------------------------------------------

def read_matrix(path: str) -> Tuple[List[str], List[List[float]]]:
    """CSV with a header row of names and rows 'name, p1, p2, ...' giving the
    row option's win rate against each column option."""
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    names = [c.strip() for c in rows[0][1:]]
    m = [[float(x) for x in r[1:]] for r in rows[1:]]
    return names, m


def average_winrates(names: Sequence[str], m: Sequence[Sequence[float]]) -> Dict[str, float]:
    """Each option's mean win rate against all others (diagonal excluded)."""
    out = {}
    for i, n in enumerate(names):
        others = [m[i][j] for j in range(len(names)) if j != i]
        out[n] = sum(others) / len(others)
    return out


def dominated(names: Sequence[str], m: Sequence[Sequence[float]]) -> List[Tuple[str, str]]:
    """Pairs (a, b) where a does at least as well as b against every option and
    strictly better against one: b is never worth picking."""
    res = []
    k = len(names)
    for a in range(k):
        for b in range(k):
            if a == b:
                continue
            ge = all(m[a][j] >= m[b][j] for j in range(k))
            gt = any(m[a][j] > m[b][j] for j in range(k))
            if ge and gt:
                res.append((names[a], names[b]))
    return res


def nash_mix(m: Sequence[Sequence[float]], iterations: int = 20000) -> List[float]:
    """Approximate equilibrium pick rates for a symmetric matchup matrix by
    fictitious play. A healthy metagame gives every option a non-trivial share;
    options at ~0 are dead, one near 1 is dominant."""
    k = len(m)
    counts = [1.0] * k
    for _ in range(iterations):
        total = sum(counts)
        mix = [c / total for c in counts]
        payoff = [sum(m[i][j] * mix[j] for j in range(k)) for i in range(k)]
        counts[max(range(k), key=lambda i: payoff[i])] += 1
    total = sum(counts)
    return [c / total for c in counts]


def metagame_error(m: Sequence[Sequence[float]], target: Sequence[Sequence[float]]) -> float:
    """Root-mean-square gap between actual and target matchup matrices, the
    objective Hernández et al. (2020) optimise toward a designer's target."""
    k = len(m)
    sq = [(m[i][j] - target[i][j]) ** 2 for i in range(k) for j in range(k) if i != j]
    return (sum(sq) / len(sq)) ** 0.5

# ---------------------------------------------------------------------------
# 6. Match quality and player balancing (research: Volz 2016 uses lead/trick
#    changes; player-balancing studies report score differential)
# ---------------------------------------------------------------------------

def score_differential(score_a: float, score_b: float) -> float:
    """Normalised gap |a-b| / (a+b): 0 = even, 1 = shutout."""
    total = score_a + score_b
    return 0.0 if total == 0 else abs(score_a - score_b) / total


def lead_changes(score_timeline: Iterable[Tuple[float, float]]) -> int:
    """Number of times the leader changed: a simple suspense measure."""
    leader, changes = 0, 0
    for a, b in score_timeline:
        now = (a > b) - (a < b)
        if now != 0 and leader != 0 and now != leader:
            changes += 1
        if now != 0:
            leader = now
    return changes


def assist_strength(rating_weak: float, rating_strong: float, max_assist: float = 1.0,
                    full_at_gap: float = 400.0) -> float:
    """Assistance level that scales with the skill gap, capped at max_assist.

    Player-balancing studies vary assistance in levels by skill gap
    (Vicencio-Moreira 2015); a linear ramp is the simplest version.
    """
    gap = max(0.0, rating_strong - rating_weak)
    return max_assist * min(1.0, gap / full_at_gap)

# ---------------------------------------------------------------------------
# 7. Retention (research: Chen et al. 2017 report churn by recent streak)
# ---------------------------------------------------------------------------

def churn_by_streak(sessions: Iterable[Tuple[str, bool]], window: int = 3) -> Dict[str, Tuple[float, int]]:
    """Churn rate after each recent-outcome pattern.

    sessions: sequence of (outcome_history, churned) where outcome_history is a
    string such as 'WLLWL' (most recent last) and churned is True if the player
    did not return. Returns {pattern: (churn_rate, n)} for the last `window`
    outcomes.
    """
    agg: Dict[str, List[int]] = {}
    for hist, churned in sessions:
        key = hist[-window:]
        if len(key) < window:
            continue
        agg.setdefault(key, [0, 0])
        agg[key][0] += int(churned)
        agg[key][1] += 1
    return {k: (c / n, n) for k, (c, n) in sorted(agg.items())}

# ---------------------------------------------------------------------------
# 8. Simulated win rates with time, reaction speed and chance as inputs
#    (research: Jaffe 2012 restricted play; Erdmann 2009 and Duersch 2020 on
#    skill vs chance; Hick 1952 and Fitts 1954 for human response times)
# ---------------------------------------------------------------------------
import random as _random
from dataclasses import dataclass, field


@dataclass
class PlayerProfile:
    """A simulated player. Time, attention and skill become numbers.

    reaction_ms: median simple reaction time (healthy adults ~200-300 ms).
    reaction_spread: lognormal sigma (0.2-0.35 is typical variability).
    apm: actions per minute available to spend (the time budget).
    decision_quality: chance of picking the best option when choosing, at
        normal speed with no pause (time pressure included).
    decision_ceiling: the same with unlimited thinking time: knowledge and
        judgement, with no time pressure. Defaults to decision_quality + 0.15.

    Thinking time (pause, slow motion):
    game_speed: 1.0 normal, 0.5 half-speed slow motion, 2.0 fast forward.
        Reaction windows and the action budget stretch by 1/game_speed.
    pause: "none" (real time), "manual" (the player must react to hit pause,
        then has unlimited time), "auto" (the game pauses itself on events,
        like Stellaris or Frostpunk auto-pause settings).
    pause_action_cap: actions per game-minute when pausing is allowed. Pausing
        makes time nearly free, so cap it to stand in for player patience.
    """
    name: str = "average"
    reaction_ms: float = 250.0
    reaction_spread: float = 0.25
    apm: float = 60.0
    decision_quality: float = 0.8
    decision_ceiling: Optional[float] = None
    game_speed: float = 1.0
    pause: str = "none"
    pause_action_cap: float = 600.0
    realtime_think_s: float = 2.0
    extra: Dict[str, float] = field(default_factory=dict)

    def sample_reaction(self, rng: _random.Random) -> float:
        return rng.lognormvariate(math.log(self.reaction_ms), self.reaction_spread)

    def reacts_in_time(self, window_ms: float, rng: _random.Random, n_choices: int = 1) -> bool:
        """One reaction event: True if the response lands inside the window.

        Real time: reaction plus Hick's-law decision time for n_choices must
        fit the window, which slow motion stretches by 1/game_speed.
        Manual pause: only a simple reaction to hit pause must fit (decision
        happens while paused). Auto pause: always in time.
        """
        window = window_ms / self.game_speed
        if self.pause == "auto":
            return True
        if self.pause == "manual":
            return self.sample_reaction(rng) <= window
        return self.sample_reaction(rng) + hick_time(n_choices) - hick_time(1) <= window

    def p_react(self, window_ms: float) -> float:
        """Analytic probability of a simple reaction within the window
        (lognormal CDF), after slow motion and auto pause."""
        if self.pause == "auto":
            return 1.0
        window = window_ms / self.game_speed
        if window <= 0:
            return 0.0
        z = (math.log(window) - math.log(self.reaction_ms)) / self.reaction_spread
        return 0.5 * (1 + math.erf(z / math.sqrt(2)))

    def actions_in(self, game_seconds: float) -> int:
        """Actions available during this much game time (the time budget)."""
        if self.pause != "none":
            return int(max(self.apm / self.game_speed, self.pause_action_cap) * game_seconds / 60.0)
        return int(self.apm * game_seconds / 60.0 / self.game_speed)

    def effective_decision_quality(self, floor: float = 0.25) -> float:
        """Decision quality after thinking time, via a speed-accuracy trade-off.

        q(t) = ceiling - (ceiling - floor) * exp(-t / tau), with tau set so
        that q(realtime_think_s) equals decision_quality. Slow motion gives
        t / game_speed seconds; any pause gives the ceiling. floor is the
        quality of a hurried guess.
        """
        ceiling = self.decision_ceiling if self.decision_ceiling is not None else min(1.0, self.decision_quality + 0.15)
        if self.pause != "none":
            return ceiling
        q0 = self.decision_quality
        if q0 >= ceiling or ceiling <= floor:
            return q0
        q0 = max(q0, floor + 1e-9)
        tau = -self.realtime_think_s / math.log((ceiling - q0) / (ceiling - floor))
        t = self.realtime_think_s / self.game_speed
        return ceiling - (ceiling - floor) * math.exp(-t / tau)


def hick_time(n_choices: int, a_ms: float = 200.0, b_ms: float = 150.0) -> float:
    """Hick's law: choice reaction time = a + b * log2(n + 1). Constants are
    illustrative; fit a and b to your own players if precision matters."""
    return a_ms + b_ms * math.log2(n_choices + 1)


def fitts_time(distance: float, width: float, a_ms: float = 50.0, b_ms: float = 150.0) -> float:
    """Fitts' law (Shannon form): movement time = a + b * log2(D/W + 1)."""
    return a_ms + b_ms * math.log2(distance / width + 1)


def monte_carlo_winrate(simulate, n: int = 2000, seed: int = 0, **kwargs) -> Dict[str, float]:
    """Run simulate(rng=..., **kwargs) -> bool n times; win rate with 95% CI.

    `simulate` is your game model. Put every resource in it: money, time
    (an action budget from PlayerProfile.apm), reaction checks
    (PlayerProfile.reacts_in_time) and chance events (rng.random()).
    """
    rng = _random.Random(seed)
    wins = sum(1 for _ in range(n) if simulate(rng=rng, **kwargs))
    rate, lo, hi = wilson_interval(wins, n)
    return {"rate": rate, "low": lo, "high": hi, "wins": wins, "n": n}


def strategy_grid(simulate, strategies: Sequence[str], players: Sequence[PlayerProfile],
                  difficulties: Sequence[str], n: int = 2000, seed: int = 0) -> Dict[Tuple[str, str, str], Dict[str, float]]:
    """Win rate for every (strategy, player, difficulty) combination."""
    out = {}
    for d in difficulties:
        for p in players:
            for s in strategies:
                out[(s, p.name, d)] = monte_carlo_winrate(simulate, n, seed, strategy=s, player=p, difficulty=d)
    return out


def best_by_cell(grid) -> Dict[Tuple[str, str], List[str]]:
    """For each (player, difficulty): the best strategy plus any whose 95%
    interval overlaps it (statistically tied)."""
    cells: Dict[Tuple[str, str], List[Tuple[str, Dict[str, float]]]] = {}
    for (s, p, d), r in grid.items():
        cells.setdefault((p, d), []).append((s, r))
    res = {}
    for cell, rows in cells.items():
        rows.sort(key=lambda t: -t[1]["rate"])
        top = rows[0][1]
        res[cell] = [s for s, r in rows if r["high"] >= top["low"]]
    return res


def dominant_strategies(grid) -> List[str]:
    """Strategies that are best (or tied for best) in EVERY cell.

    A non-empty answer means one playstyle wins everywhere: upgrades or
    difficulty settings are not making choices matter.
    """
    cells = best_by_cell(grid)
    sets = [set(v) for v in cells.values()]
    return sorted(set.intersection(*sets)) if sets else []


def restricted_play(simulate, base_kwargs: Dict, restrictions: Dict[str, Dict],
                    n: int = 2000, seed: int = 0) -> Dict[str, Dict[str, float]]:
    """Jaffe et al. (2012) restricted play: how much does winning depend on
    each resource, upgrade or option?

    restrictions: {label: kwargs that override base_kwargs}, e.g.
    {"no insulation": {"banned": {"insulation"}}}. Returns, per label, the
    restricted win rate and the drop from the full game. A drop near 0 means
    the resource is optional (skippable); a large drop means it is mandatory;
    a negative drop means the option is a trap.
    """
    full = monte_carlo_winrate(simulate, n, seed, **base_kwargs)
    out = {"(full game)": dict(full, drop=0.0)}
    for label, override in restrictions.items():
        kw = dict(base_kwargs)
        kw.update(override)
        r = monte_carlo_winrate(simulate, n, seed, **kw)
        out[label] = dict(r, drop=full["rate"] - r["rate"])
    return out


def skill_share(simulate, players: Sequence[PlayerProfile], n: int = 2000, seed: int = 0,
                **kwargs) -> Dict[str, float]:
    """Share of outcome variance explained by who is playing (vs chance).

    Between-player variance of win/loss divided by total variance (eta
    squared). Near 0: outcomes are mostly luck for this player range; higher:
    skill matters. In the spirit of Gilbert & Wells (2019), who define luck as
    what effective skill differences don't explain, and Erdmann (2009), who
    shows the answer depends on which players you compare.
    """
    rates = [monte_carlo_winrate(simulate, n, seed + i, player=p, **kwargs)["rate"]
             for i, p in enumerate(players)]
    mean = sum(rates) / len(rates)
    total = mean * (1 - mean)
    between = sum((r - mean) ** 2 for r in rates) / len(rates)
    return {"skill_share": between / total if total > 0 else 0.0,
            **{p.name: r for p, r in zip(players, rates)}}

def monte_carlo_score(simulate, n: int = 1000, seed: int = 0, **kwargs) -> Dict[str, float]:
    """Like monte_carlo_winrate, but simulate returns a number (score, days
    survived, time to clear). Mean with a normal-approximation 95% CI.
    Scores separate strong players after win rates hit 100%."""
    rng = _random.Random(seed)
    xs = [float(simulate(rng=rng, **kwargs)) for _ in range(n)]
    m = sum(xs) / n
    sd = (sum((x - m) ** 2 for x in xs) / (n - 1)) ** 0.5 if n > 1 else 0.0
    half = 1.96 * sd / math.sqrt(n)
    return {"mean": m, "low": m - half, "high": m + half, "sd": sd, "n": n}

# ---------------------------------------------------------------------------
# 9. Calibration: fit the models to real playtest / telemetry data
# ---------------------------------------------------------------------------

def fit_reaction(reaction_times_ms: Sequence[float]) -> Dict[str, float]:
    """Fit the lognormal reaction model: median and spread (sigma of logs).

    Use response times from logs (time from a cue appearing to the player's
    response). Drop anticipations (< ~100 ms) and lapses (> ~2 s) first.
    """
    logs = [math.log(x) for x in reaction_times_ms if x > 0]
    mu = sum(logs) / len(logs)
    sigma = (sum((l - mu) ** 2 for l in logs) / (len(logs) - 1)) ** 0.5
    return {"reaction_ms": math.exp(mu), "reaction_spread": sigma, "n": len(logs)}


def fit_apm(action_counts: Sequence[int], minutes: Sequence[float]) -> float:
    """Actions per minute across sessions (total actions / total minutes)."""
    return sum(action_counts) / sum(minutes)


def fit_decision_curve(think_times_s: Sequence[float], correct: Sequence[int],
                       floor: float = 0.25) -> Dict[str, float]:
    """Fit q(t) = ceiling - (ceiling - floor) * exp(-t / tau) to decisions.

    think_times_s: time the player took before each choice (or time available).
    correct: 1 if they chose the option your analysis/agents rate best.
    Maximum likelihood by grid search; returns ceiling, tau and the implied
    quality at 2 s (the real-time default in PlayerProfile).
    """
    best = None
    for c in [floor + 0.01 * i for i in range(1, int((1 - floor) * 100) + 1)]:
        for tau in [0.1 * 1.25 ** k for k in range(30)]:
            ll = 0.0
            for t, y in zip(think_times_s, correct):
                q = min(1 - 1e-9, max(1e-9, c - (c - floor) * math.exp(-t / tau)))
                ll += math.log(q) if y else math.log(1 - q)
            if best is None or ll > best[0]:
                best = (ll, c, tau)
    _, c, tau = best
    return {"decision_ceiling": c, "tau_s": tau,
            "decision_quality_at_2s": c - (c - floor) * math.exp(-2.0 / tau),
            "log_likelihood": best[0]}


def profile_from_logs(name: str, reaction_times_ms=None, action_counts=None, minutes=None,
                      think_times_s=None, correct=None) -> PlayerProfile:
    """Build a PlayerProfile from whatever logs you have; missing parts keep
    the defaults."""
    kw: Dict[str, float] = {}
    if reaction_times_ms:
        r = fit_reaction(reaction_times_ms)
        kw.update(reaction_ms=r["reaction_ms"], reaction_spread=r["reaction_spread"])
    if action_counts and minutes:
        kw["apm"] = fit_apm(action_counts, minutes)
    if think_times_s and correct:
        d = fit_decision_curve(think_times_s, correct)
        kw.update(decision_ceiling=d["decision_ceiling"], decision_quality=d["decision_quality_at_2s"])
    return PlayerProfile(name=name, **kw)


def calibrate_model(simulate, observed: Dict[Tuple, Tuple[int, int]], param_grid: Dict[str, Sequence],
                    make_kwargs, n: int = 400, seed: int = 0) -> List[Tuple[float, Dict]]:
    """Choose model parameters so simulated win rates match observed ones.

    observed: {cell: (wins, games)}, e.g. {("average", "hard"): (31, 80)}.
    param_grid: {tuning_name: candidate values}; every combination is tried.
    make_kwargs(cell, tuning) -> kwargs for simulate for that cell.
    Score = binomial log-likelihood of the observed data under the simulated
    rates. Returns all candidates, best first. Check the best fit's simulated
    rates against the data before trusting the model.
    """
    import itertools
    names = list(param_grid)
    results = []
    for combo in itertools.product(*(param_grid[k] for k in names)):
        tuning = dict(zip(names, combo))
        ll = 0.0
        for cell, (wins, games) in observed.items():
            p = monte_carlo_winrate(simulate, n, seed, **make_kwargs(cell, tuning))["rate"]
            p = min(1 - 1e-4, max(1e-4, p))
            ll += wins * math.log(p) + (games - wins) * math.log(1 - p)
        results.append((ll, tuning))
    return sorted(results, key=lambda t: -t[0])

# ---------------------------------------------------------------------------
# 10. Exploit search: find strong strategies nobody listed (research: Volz
#     2016, Morosan & Poli 2017 use evolutionary search for balancing)
# ---------------------------------------------------------------------------

def search_strategies(simulate, random_strategy, mutate, n_eval: int = 300, generations: int = 25,
                      population: int = 16, elite: int = 4, seed: int = 0, crossover=None,
                      **kwargs) -> List[Tuple[float, object]]:
    """Evolutionary search for the strongest strategy.

    random_strategy(rng) -> a strategy (e.g. an upgrade order list);
    mutate(strategy, rng) -> a changed copy; crossover(a, b, rng) optional.
    Fitness = simulated win rate (fresh seeds every generation, so lucky
    noise doesn't survive). Returns the final population, best first, as
    (win_rate, strategy). If the best beats your intended strategies by a
    clear margin, players will find it too.
    """
    rng = _random.Random(seed)
    pop = [random_strategy(rng) for _ in range(population)]
    scored: List[Tuple[float, object]] = []
    for g in range(generations):
        scored = [(monte_carlo_winrate(simulate, n_eval, seed + 1000 * g + i, strategy=s, **kwargs)["rate"], s)
                  for i, s in enumerate(pop)]
        scored.sort(key=lambda t: -t[0])
        parents = [s for _, s in scored[:elite]]
        pop = list(parents)
        while len(pop) < population:
            a = rng.choice(parents)
            child = crossover(a, rng.choice(parents), rng) if crossover else a
            pop.append(mutate(child, rng))
    final = [(monte_carlo_winrate(simulate, n_eval * 4, seed + 999_999 + i, strategy=s, **kwargs)["rate"], s)
             for i, s in enumerate(pop[:elite])]
    return sorted(final, key=lambda t: -t[0])


def mutate_sequence(options: Sequence) -> "callable":
    """Ready-made mutate for build/upgrade orders: swap, replace or drop."""
    def _mutate(seq, rng):
        s = list(seq)
        op = rng.random()
        if op < 0.4 and len(s) > 1:
            i, j = rng.sample(range(len(s)), 2)
            s[i], s[j] = s[j], s[i]
        elif op < 0.8 and s:
            s[rng.randrange(len(s))] = rng.choice(list(options))
        elif op < 0.9 and len(s) > 1:
            s.pop(rng.randrange(len(s)))
        else:
            s.insert(rng.randrange(len(s) + 1), rng.choice(list(options)))
        return s
    return _mutate

# ---------------------------------------------------------------------------
# 11. Sensitivity: which numbers matter, and is the balance fragile?
# ---------------------------------------------------------------------------

def sensitivity(simulate, base_tuning: Dict[str, float], change: float = 0.10, n: int = 2000,
                seed: int = 0, **kwargs) -> List[Dict[str, float]]:
    """One-at-a-time sensitivity of win rate to each tuning number.

    Each parameter is moved by -change and +change (relative), everything
    else fixed; the same random seed is used for every run (common random
    numbers), so differences are mostly the parameter's effect. Returns rows
    sorted by impact. 'elasticity' = % change in win rate per % change in the
    parameter; above ~2 in absolute value the balance is fragile there.
    """
    base = monte_carlo_winrate(simulate, n, seed, tuning=base_tuning, **kwargs)["rate"]
    rows = []
    for k, v in base_tuning.items():
        if not isinstance(v, (int, float)) or v == 0:
            continue
        lo = dict(base_tuning, **{k: v * (1 - change)})
        hi = dict(base_tuning, **{k: v * (1 + change)})
        r_lo = monte_carlo_winrate(simulate, n, seed, tuning=lo, **kwargs)["rate"]
        r_hi = monte_carlo_winrate(simulate, n, seed, tuning=hi, **kwargs)["rate"]
        swing = r_hi - r_lo
        el = (swing / (2 * change)) / base if base > 0 else math.inf
        rows.append({"param": k, "down": r_lo, "base": base, "up": r_hi, "swing": swing, "elasticity": el})
    return sorted(rows, key=lambda r: -abs(r["swing"]))

# ---------------------------------------------------------------------------
# 12. Learning curves and "easy to learn, hard to master" (research: power
#     law of practice, Newell & Rosenbloom 1981; exponential alternative,
#     Heathcote et al. 2000; game data, Stafford & Dewar 2014; depth as a
#     long skill chain, Lantz et al. 2017)
# ---------------------------------------------------------------------------

def practice_progress(session: float, rate: float = 0.5, shape: str = "power") -> float:
    """Fraction of the way from novice to own ceiling after `session` sessions.

    power: 1 - session^(-rate) (session >= 1), the power law of practice;
    exponential: 1 - exp(-rate * (session - 1)). Group averages look like
    power laws; individuals are often closer to exponential (Heathcote 2000).
    """
    if session <= 1:
        return 0.0
    if shape == "exponential":
        return 1 - math.exp(-rate * (session - 1))
    return 1 - session ** (-rate)


def fit_learning_curve(sessions: Sequence[float], performance: Sequence[float]) -> Dict[str, Dict[str, float]]:
    """Fit y = A - B * f(s) for f = s^(-c) (power) and exp(-c (s-1))
    (exponential) to one player's or a cohort's performance by session.

    For each c on a grid, A and B come from least squares; the c with the
    lowest squared error wins. Compare the two shapes' sse: game data often
    favour the exponential for individuals (Heathcote 2000; Gaschler 2014 for
    chess). A = asymptote (the player's ceiling), c = learning rate.
    """
    def fit(fn):
        best = None
        for k in range(1, 300):
            c = 0.005 * 1.03 ** k
            xs = [fn(s, c) for s in sessions]
            n = len(xs)
            mx, my = sum(xs) / n, sum(performance) / n
            sxx = sum((x - mx) ** 2 for x in xs)
            if sxx == 0:
                continue
            slope = sum((x - mx) * (y - my) for x, y in zip(xs, performance)) / sxx
            a = my - slope * mx
            sse = sum((y - (a + slope * x)) ** 2 for x, y in zip(xs, performance))
            if best is None or sse < best["sse"]:
                best = {"A": a, "B": -slope, "c": c, "sse": sse}
        return best
    return {"power": fit(lambda s, c: s ** (-c)),
            "exponential": fit(lambda s, c: math.exp(-c * (s - 1)))}


def learner_at(novice: PlayerProfile, expert: PlayerProfile, progress: float,
               name: Optional[str] = None) -> PlayerProfile:
    """Interpolate a player between a novice and an expert profile.
    Reaction time interpolates in log space; others linearly."""
    p = max(0.0, min(1.0, progress))
    lerp = lambda a, b: a + (b - a) * p  # noqa: E731
    ceil_n = novice.decision_ceiling if novice.decision_ceiling is not None else min(1.0, novice.decision_quality + 0.15)
    ceil_e = expert.decision_ceiling if expert.decision_ceiling is not None else min(1.0, expert.decision_quality + 0.15)
    return PlayerProfile(
        name=name or f"progress {p:.2f}",
        reaction_ms=math.exp(lerp(math.log(novice.reaction_ms), math.log(expert.reaction_ms))),
        reaction_spread=lerp(novice.reaction_spread, expert.reaction_spread),
        apm=lerp(novice.apm, expert.apm),
        decision_quality=lerp(novice.decision_quality, expert.decision_quality),
        decision_ceiling=lerp(ceil_n, ceil_e),
        game_speed=novice.game_speed, pause=novice.pause)


def learning_curve(simulate, novice: PlayerProfile, expert: PlayerProfile,
                   sessions: Sequence[int] = (1, 2, 3, 5, 8, 13, 21, 34, 55, 89),
                   rate: float = 0.5, shape: str = "power", n: int = 1000, seed: int = 0,
                   score: bool = False, **kwargs) -> List[Dict[str, float]]:
    """Win rate (or mean score, with score=True) as a player practises.

    Each session count maps to progress via practice_progress, then to an
    interpolated PlayerProfile. With score=True, `simulate` itself must
    return a number (wrap it so it does); scores keep the curve informative
    after the win rate reaches 100%.
    """
    out = []
    for s in sessions:
        prog = practice_progress(s, rate, shape)
        p = learner_at(novice, expert, prog)
        if score:
            r = monte_carlo_score(simulate, n, seed, player=p, **kwargs)
            out.append({"session": s, "progress": prog, "value": r["mean"], "low": r["low"], "high": r["high"]})
        else:
            r = monte_carlo_winrate(simulate, n, seed, player=p, **kwargs)
            out.append({"session": s, "progress": prog, "value": r["rate"], "low": r["low"], "high": r["high"]})
    return out


def mastery_profile(curve: Sequence[Dict[str, float]], early_target: float,
                    max_value: Optional[float] = None) -> Dict[str, float]:
    """Summarise a learning curve as "easy to learn, hard to master".

    floor: value at the first session (how good a newcomer is).
    sessions_to_target: first session reaching early_target (how fast the
        game becomes rewarding); inf if never.
    late_gain: value at the last session minus value at the middle one.
        Clearly above 0 = there is still more to master late on (high
        ceiling); about 0 = mastered early (shallow).
    saturation_session: first session within 5% of the final value range.
    Read together: a low sessions_to_target with a positive late_gain and a
    late saturation_session is "easy to learn, hard to master".
    """
    vals = [c["value"] for c in curve]
    sess = [c["session"] for c in curve]
    first, last = vals[0], vals[-1]
    mid = vals[len(vals) // 2]
    to_target = next((s for s, v in zip(sess, vals) if v >= early_target), math.inf)
    rng_ = (max_value if max_value is not None else max(vals)) - min(vals)
    sat = next((s for s, v in zip(sess, vals) if rng_ > 0 and last - v <= 0.05 * rng_), sess[-1])
    return {"floor": first, "sessions_to_target": to_target, "late_gain": last - mid,
            "saturation_session": sat, "final": last}


def skill_chain_length(simulate, ladder: Sequence[PlayerProfile], n: int = 2000, seed: int = 0,
                       score: bool = False, **kwargs) -> Dict[str, object]:
    """Strategic depth as a skill chain (in the spirit of Lantz et al. 2017).

    ladder: profiles from weakest to strongest. Counts how many consecutive
    steps produce a statistically clear improvement (95% intervals don't
    overlap). A long chain means skill keeps paying off: "hard to master".
    """
    res = []
    for i, p in enumerate(ladder):
        r = (monte_carlo_score if score else monte_carlo_winrate)(simulate, n, seed + i, player=p, **kwargs)
        res.append((p.name, r["mean"] if score else r["rate"], r["low"], r["high"]))
    steps = sum(1 for a, b in zip(res, res[1:]) if b[2] > a[3])
    return {"chain_length": steps, "levels": res}

# ---------------------------------------------------------------------------
# 13. Randomness that feels fair: pseudo-random distribution, streaks, pity,
#     collections (research: players misjudge streaks, Tversky & Kahneman
#     1971; streakiness in League of Legends, Kou et al. 2018; biased
#     sequences that feel more random, Temsiririrkkul et al. 2014)
# ---------------------------------------------------------------------------

def prd_constant(p: float, tol: float = 1e-10) -> float:
    """Constant C for a pseudo-random distribution with average rate p.

    PRD (as in Dota 2): the chance on the N-th try since the last success is
    C * N, so long dry streaks become impossible while the long-run rate
    stays p. Solved by bisection on 1 / E[tries per success] = p.
    e.g. p = 0.25 -> C ~ 0.0847.
    """
    if not 0 < p < 1:
        raise ValueError("p must be in (0, 1)")

    def rate(c):
        expected, survive, n = 0.0, 1.0, 1
        while True:
            q = min(1.0, c * n)
            expected += n * survive * q
            survive *= 1 - q
            if q >= 1.0 or survive < 1e-15:
                return 1.0 / expected
            n += 1

    lo, hi = 0.0, p
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if rate(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


class PRDRoller:
    """Stateful pseudo-random roller: call roll(rng) each attempt."""

    def __init__(self, p: float):
        self.c = prd_constant(p)
        self.n = 0

    def roll(self, rng: _random.Random) -> bool:
        self.n += 1
        if rng.random() < min(1.0, self.c * self.n):
            self.n = 0
            return True
        return False

    def max_tries(self) -> int:
        """Longest possible wait (C*N reaches 1)."""
        return math.ceil(1 / self.c)


def streak_probability(p_fail: float, k: int, n: int) -> float:
    """Chance of at least one run of k or more failures in n independent tries.

    The number to check before players call your RNG broken: with a 75% hit
    chance, 4 misses in a row somewhere in 200 attacks is likely.
    """
    # dp[j] = probability of being in a current fail run of length j, no run of k yet
    dp = [1.0] + [0.0] * (k - 1)
    hit = 0.0
    for _ in range(n):
        new = [0.0] * k
        new[0] = sum(dp) * (1 - p_fail)
        for j in range(k - 1):
            new[j + 1] = dp[j] * p_fail
        hit += dp[k - 1] * p_fail
        dp = new
    return hit


def pity_distribution(base_p: float, hard_pity: Optional[int] = None, soft_start: Optional[int] = None,
                      soft_step: float = 0.0) -> Dict[str, object]:
    """Draws needed for one success with a pity system (gacha, loot, drops).

    base_p: chance per draw; soft_start: draw number where the chance starts
    rising by soft_step per draw; hard_pity: draw that guarantees success.
    Returns expected draws, percentiles (50/90/99%) and the full
    distribution, so you can state "90% of players get it within X draws".
    """
    probs, survive, n = [], 1.0, 0
    limit = hard_pity or 100000
    while survive > 1e-12 and n < limit:
        n += 1
        q = base_p
        if soft_start is not None and n >= soft_start:
            q = base_p + soft_step * (n - soft_start + 1)
        if hard_pity is not None and n >= hard_pity:
            q = 1.0
        q = min(1.0, q)
        probs.append(survive * q)
        survive *= 1 - q
    expected = sum((i + 1) * pr for i, pr in enumerate(probs))
    cum, pct = 0.0, {}
    for i, pr in enumerate(probs):
        cum += pr
        for level in (0.5, 0.9, 0.99):
            if level not in pct and cum >= level:
                pct[level] = i + 1
    return {"expected": expected, "effective_rate": 1 / expected, "p50": pct.get(0.5),
            "p90": pct.get(0.9), "p99": pct.get(0.99), "distribution": probs}


def expected_draws_to_collect(drop_rates: Sequence[float], steps: int = 20000) -> float:
    """Expected draws to collect every item at least once (coupon collector
    with unequal rates). drop_rates may sum to < 1 (the rest is filler).

    E[T] = integral_0^inf (1 - prod_i (1 - exp(-p_i t))) dt, computed
    numerically. Use it to price collections and set duplicate protection.
    """
    pmin = min(drop_rates)
    t_max = (math.log(len(drop_rates)) + 25) / pmin
    h = t_max / steps
    f = lambda t: 1 - math.prod(1 - math.exp(-p * t) for p in drop_rates)  # noqa: E731
    total = f(0) + f(t_max)
    for i in range(1, steps):
        total += (4 if i % 2 else 2) * f(i * h)
    return total * h / 3

# ---------------------------------------------------------------------------
# 14. Playtests and perceived balance (standard statistics; questionnaires
#     and protocol in references/playtest-template.md)
# ---------------------------------------------------------------------------
from statistics import NormalDist as _ND


def ab_sample_size_proportions(p1: float, p2: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Players per group to detect a change in a rate (win rate, retention)
    from p1 to p2 with a two-sided test."""
    za = _ND().inv_cdf(1 - alpha / 2)
    zb = _ND().inv_cdf(power)
    pbar = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p1 - p2) ** 2)


def ab_sample_size_means(effect_size_d: float, alpha: float = 0.05, power: float = 0.8,
                         within_subjects: bool = False) -> int:
    """Players needed to detect a questionnaire difference of Cohen's d.

    Between groups: per group. Within subjects (everyone plays both
    versions): total, assuming the d given is for the paired differences.
    """
    za = _ND().inv_cdf(1 - alpha / 2)
    zb = _ND().inv_cdf(power)
    if within_subjects:
        return math.ceil(((za + zb) / effect_size_d) ** 2 + 2)
    return math.ceil(2 * ((za + zb) / effect_size_d) ** 2 + 1)


def two_proportion_test(wins1: int, n1: int, wins2: int, n2: int) -> Dict[str, float]:
    """Two-sided z-test for a difference between two rates."""
    p1, p2 = wins1 / n1, wins2 / n2
    p = (wins1 + wins2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se if se > 0 else 0.0
    return {"diff": p1 - p2, "z": z, "p_value": 2 * (1 - _ND().cdf(abs(z)))}


def spearman(x: Sequence[float], y: Sequence[float]) -> float:
    """Spearman rank correlation (average ranks for ties)."""
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (sx * sy) if sx and sy else 0.0


def perceived_vs_measured(items: Dict[str, Tuple[float, float]]) -> Dict[str, object]:
    """Compare what players feel with what the numbers say.

    items: {name: (perceived_strength, measured_strength)}, e.g. mean
    "this hero feels overpowered" rating vs. measured win rate. Returns the
    rank correlation and the items where perception and measurement disagree
    most (difference of z-scores). Those are the ones to fix with feedback,
    visibility or tuning, depending on which side is "wrong".
    """
    names = list(items)
    per = [items[n][0] for n in names]
    mea = [items[n][1] for n in names]
    z = lambda v: [(a - sum(v) / len(v)) / ((sum((b - sum(v) / len(v)) ** 2 for b in v) / len(v)) ** 0.5 or 1) for a in v]  # noqa: E731
    gaps = sorted(((n, zp - zm) for n, zp, zm in zip(names, z(per), z(mea))), key=lambda t: -abs(t[1]))
    return {"spearman": spearman(per, mea), "mismatches": gaps}


def likert_summary(responses: Sequence[int], scale_max: int = 7) -> Dict[str, float]:
    """Median, mean and top-2-box share for one questionnaire item."""
    s = sorted(responses)
    n = len(s)
    med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    return {"median": med, "mean": sum(s) / n, "top2": sum(1 for r in s if r >= scale_max - 1) / n, "n": n}

# ---------------------------------------------------------------------------
# 15. Teams and asymmetric multiplayer (standard: Elo; Glicko, Glickman
#     1999; TrueSkill handles teams and uncertainty more fully)
# ---------------------------------------------------------------------------

def team_win_prob(team_a: Sequence[float], team_b: Sequence[float], method: str = "mean",
                  scale: float = 400.0) -> float:
    """Win probability from member ratings.

    method "mean" suits games where each player's contribution is similar;
    "max_weighted" weights the strongest player double (carry-heavy games).
    Check which fits your match data before relying on it.
    """
    def agg(t):
        if method == "max_weighted":
            return (sum(t) + max(t)) / (len(t) + 1)
        return sum(t) / len(t)
    return elo_expected(agg(team_a), agg(team_b), scale)


def balance_teams(ratings: Dict[str, float], n_teams: int = 2, iterations: int = 2000,
                  seed: int = 0) -> Dict[str, object]:
    """Split players into equal-size teams with the closest mean ratings.

    Snake draft, then random pairwise swaps that reduce the gap between the
    strongest and weakest team mean.
    """
    rng = _random.Random(seed)
    names = sorted(ratings, key=lambda n: -ratings[n])
    teams = [[] for _ in range(n_teams)]
    for i, n in enumerate(names):
        rnd, pos = divmod(i, n_teams)
        teams[pos if rnd % 2 == 0 else n_teams - 1 - pos].append(n)
    mean = lambda t: sum(ratings[x] for x in t) / len(t)  # noqa: E731
    gap = lambda ts: max(mean(t) for t in ts) - min(mean(t) for t in ts)  # noqa: E731
    best = gap(teams)
    for _ in range(iterations):
        a, b = rng.sample(range(n_teams), 2)
        i, j = rng.randrange(len(teams[a])), rng.randrange(len(teams[b]))
        teams[a][i], teams[b][j] = teams[b][j], teams[a][i]
        g = gap(teams)
        if g <= best:
            best = g
        else:
            teams[a][i], teams[b][j] = teams[b][j], teams[a][i]
    return {"teams": teams, "means": [mean(t) for t in teams], "gap": best,
            "p_first_beats_second": elo_expected(mean(teams[0]), mean(teams[1]))}


def side_advantage(matches: Sequence[Tuple[float, float, bool]], lr: float = 0.5,
                   steps: int = 4000) -> Dict[str, float]:
    """Advantage of one side in an asymmetric game, controlling for skill.

    matches: (rating of the player on side X, rating of the opponent, side X
    won). Fits logit P(X wins) = a + b * (rating diff / 400). Returns P(side X
    wins) at equal skill and the advantage in rating points (a / b * 400):
    "playing side X is worth about N rating points".
    """
    xs = [(rx - ro) / 400 for rx, ro, _ in matches]
    ys = [1 if w else 0 for _, _, w in matches]
    a = b = 0.0
    n = len(xs)
    for _ in range(steps):
        ga = gb = 0.0
        for x, y in zip(xs, ys):
            e = y - logistic(a + b * x)
            ga += e
            gb += e * x
        a += lr * ga / n
        b += lr * gb / n
    return {"p_side_wins_equal_skill": logistic(a), "rating_points": (a / b * 400) if b else math.inf,
            "skill_slope": b}


def composition_winrates(matches: Sequence[Tuple[Sequence[str], bool]], min_games: int = 30) -> List[Tuple[str, float, float, float, int]]:
    """Win rate per team composition (order-insensitive), with 95% CI.

    matches: (list of roles/heroes on the team, won). Only compositions with
    at least min_games are returned, best first.
    """
    agg: Dict[str, List[int]] = {}
    for comp, won in matches:
        key = "+".join(sorted(comp))
        agg.setdefault(key, [0, 0])
        agg[key][0] += int(won)
        agg[key][1] += 1
    rows = []
    for k, (w, g) in agg.items():
        if g >= min_games:
            r, lo, hi = wilson_interval(w, g)
            rows.append((k, r, lo, hi, g))
    return sorted(rows, key=lambda t: -t[1])

# ---------------------------------------------------------------------------
# 16. Live-service economies and monetization (research: faucets/sinks and
#     inflation in MMOs, e.g. Old School RuneScape analyses; inequality in
#     virtual worlds, Fuchs & Thurner 2014; loot boxes and problem gambling,
#     Zendle & Cairns 2018)
# ---------------------------------------------------------------------------

def simulate_money_supply(days: int, start_players: float, faucet_per_player_day: float,
                          sink_share_per_day: float, fixed_sink_per_player_day: float = 0.0,
                          player_growth: float = 0.0, churn: float = 0.0,
                          goods_per_player_day: float = 1.0, start_money_per_player: float = 0.0) -> List[Dict[str, float]]:
    """Currency in circulation and a price index for a persistent economy.

    Faucets (quest rewards, drops) add currency per active player per day;
    sinks remove a share of holdings (taxes, repairs, decay) and/or a fixed
    amount per player (fees, consumables). Leavers take their holdings with
    them. Price index follows the quantity theory of money: money per
    player / goods per player, normalised to day 1. A rising index is
    inflation: new players' earnings buy less every week.
    """
    players = start_players
    money = start_players * start_money_per_player
    out, base = [], None
    for d in range(days):
        money += players * faucet_per_player_day
        money -= money * sink_share_per_day + min(money, players * fixed_sink_per_player_day)
        money = max(0.0, money)
        leave = players * churn
        money -= money * (leave / players if players else 0)
        players = players - leave + players * player_growth
        price = (money / players) / goods_per_player_day if players else 0.0
        if base is None:
            base = price or 1.0
        out.append({"day": d + 1, "players": players, "money": money, "money_per_player": money / players if players else 0.0,
                    "price_index": price / base})
    return out


def steady_state_money_per_player(faucet_per_player_day: float, sink_share_per_day: float,
                                  fixed_sink_per_player_day: float = 0.0) -> float:
    """Money per player where faucets equal sinks (stable population).
    inf when the share-based sink is zero and faucets exceed fixed sinks:
    the economy inflates forever without a proportional sink."""
    net = faucet_per_player_day - fixed_sink_per_player_day
    if sink_share_per_day <= 0:
        return math.inf if net > 0 else 0.0
    return max(0.0, net) / sink_share_per_day


def gini(values: Sequence[float]) -> float:
    """Gini coefficient of wealth (0 = equal, 1 = one player owns all)."""
    v = sorted(max(0.0, x) for x in values)
    n, total = len(v), sum(v)
    if n == 0 or total == 0:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(v))
    return (2 * cum) / (n * total) - (n + 1) / n


def spend_concentration(spends: Sequence[float], top: Sequence[float] = (0.01, 0.1)) -> Dict[str, float]:
    """Share of revenue from the top spenders. Heavy dependence on a tiny
    share of players is a business risk and, with random paid rewards, an
    ethical one (spending on loot boxes is linked to problem gambling)."""
    s = sorted(spends, reverse=True)
    total = sum(s) or 1.0
    return {f"top_{int(t * 100)}pct_share": sum(s[:max(1, int(len(s) * t))]) / total for t in top}


def pay_to_win_check(payer_wins: int, payer_games: int, free_wins: int, free_games: int) -> Dict[str, float]:
    """Do paying players win more at the same skill? Compare matched
    brackets only (same rating band), or skill differences will masquerade
    as pay-to-win."""
    t = two_proportion_test(payer_wins, payer_games, free_wins, free_games)
    return {"payer_rate": payer_wins / payer_games, "free_rate": free_wins / free_games, **t}


def grind_hours_equivalent(price_money: float, currency_per_money: float, currency_per_hour: float) -> float:
    """Hours of play a free player needs to earn what price_money buys."""
    return price_money * currency_per_money / currency_per_hour

# ---------------------------------------------------------------------------
# 17. Charts (optional: needs matplotlib)
# ---------------------------------------------------------------------------

def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError as e:
        raise ImportError("Charts need matplotlib: pip install matplotlib") from e


def plot_series(series: Dict[str, Sequence[float]], path: str, title: str = "", xlabel: str = "",
                ylabel: str = "", x: Optional[Sequence[float]] = None, log_y: bool = False) -> str:
    """Line chart of named series (cost vs income, money supply, intensity
    over time, learning curves). Saves a PNG and returns its path."""
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7, 4))
    for name, ys in series.items():
        ax.plot(x if x is not None else range(1, len(ys) + 1), ys, label=name, linewidth=2)
    if log_y:
        ax.set_yscale("log")
    ax.set_title(title, loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    if len(series) > 1:
        ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_heatmap(rows: Sequence[str], cols: Sequence[str], values: Sequence[Sequence[float]], path: str,
                 title: str = "", vmin: float = 0.0, vmax: float = 1.0, fmt: str = "{:.2f}") -> str:
    """Annotated heatmap, e.g. win rate by strategy (rows) x player/difficulty
    (columns), or a matchup matrix."""
    plt = _plt()
    fig, ax = plt.subplots(figsize=(1.1 * len(cols) + 2.5, 0.55 * len(rows) + 1.5))
    im = ax.imshow(values, cmap="viridis", vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(len(cols)), labels=cols, rotation=40, ha="right")
    ax.set_yticks(range(len(rows)), labels=rows)
    for i, r in enumerate(values):
        for j, v in enumerate(r):
            ax.text(j, i, fmt.format(v), ha="center", va="center",
                    color="white" if v < (vmin + vmax) / 2 else "black", fontsize=8)
    ax.set_title(title, loc="left")
    fig.colorbar(im, ax=ax, fraction=0.03)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_strategy_grid(grid, path: str, title: str = "Win rate by strategy") -> str:
    """Heatmap straight from strategy_grid output."""
    strategies = list(dict.fromkeys(k[0] for k in grid))      # keep the order given
    cols = list(dict.fromkeys((k[2], k[1]) for k in grid))
    vals = [[grid[(s, p, d)]["rate"] for d, p in cols] for s in strategies]
    return plot_heatmap(strategies, [f"{d}/{p}" for d, p in cols], vals, path, title)

# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def _main(argv: Optional[Sequence[str]] = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    w = sub.add_parser("winrate", help="win rate with 95%% interval and verdict")
    w.add_argument("wins", type=int)
    w.add_argument("games", type=int)
    w.add_argument("--target", type=float, default=0.5)
    w.add_argument("--tolerance", type=float, default=0.02)

    e = sub.add_parser("elo", help="expected score of A vs B")
    e.add_argument("a", type=float)
    e.add_argument("b", type=float)

    t = sub.add_parser("ttk", help="effective HP and time to kill")
    t.add_argument("--hp", type=float, required=True)
    t.add_argument("--armor", type=float, default=0.0, help="damage reduction 0-1")
    t.add_argument("--dps", type=float, required=True)

    mx = sub.add_parser("matrix", help="analyse a matchup matrix CSV")
    mx.add_argument("csv")

    d = sub.add_parser("dda", help="one DDA controller step")
    d.add_argument("--target", type=float, default=0.6)
    d.add_argument("--results", required=True, help="comma list of 1/0")
    d.add_argument("--difficulty", type=float, required=True)
    d.add_argument("--gain", type=float, default=1.0)

    a = p.parse_args(argv)
    if a.cmd == "winrate":
        r, lo, hi = wilson_interval(a.wins, a.games)
        print(f"win rate {r:.3f}  95% CI [{lo:.3f}, {hi:.3f}]  -> {is_imbalanced(a.wins, a.games, a.target, a.tolerance)}")
        print(f"games needed for +/-{a.tolerance:.0%}: {games_needed(a.tolerance)}")
    elif a.cmd == "elo":
        print(f"P(A wins) = {elo_expected(a.a, a.b):.3f}")
    elif a.cmd == "ttk":
        ehp = effective_hp(a.hp, a.armor)
        print(f"effective HP {ehp:.1f}, time to kill {time_to_kill(ehp, a.dps):.2f}s")
    elif a.cmd == "matrix":
        names, m = read_matrix(a.csv)
        for n, v in sorted(average_winrates(names, m).items(), key=lambda t: -t[1]):
            print(f"{n:>16}: avg win rate {v:.3f}")
        dom = dominated(names, m)
        print("dominated:", ", ".join(f"{x} beats {y}" for x, y in dom) or "none")
        mix = nash_mix(m)
        print("equilibrium pick rates:", ", ".join(f"{n} {s:.2f}" for n, s in zip(names, mix)))
    elif a.cmd == "dda":
        res = [int(x) for x in a.results.split(",") if x.strip()]
        print(f"new difficulty {dda_step(a.difficulty, res, a.target, a.gain):.3f}")


if __name__ == "__main__":
    _main()
