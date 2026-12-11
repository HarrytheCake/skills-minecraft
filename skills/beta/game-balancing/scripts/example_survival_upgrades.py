"""Worked example: a small Frostpunk-like survival economy.

Survive 30 days of cold. Coal heats the city; food feeds it. Each day the
player can spend a limited number of actions (time budget from APM) on
upgrades. Storms are chance events; during a storm the player must react
within a time window (reaction speed) or lose coal. Difficulty scales the
cold.

Every number here is invented to show the method. Replace `simulate` with a
model of your own game.

Run:  python example_survival_upgrades.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dataclasses import replace  # noqa: E402
from balance_tools import (PlayerProfile, monte_carlo_winrate, calibrate_model, fit_reaction,  # noqa: E402
                           fit_decision_curve, search_strategies, mutate_sequence, sensitivity,
                           learning_curve, mastery_profile, skill_chain_length, learner_at, dominant_strategies, best_by_cell,  # noqa: E402
                           restricted_play, skill_share, strategy_grid)

UPGRADES = {            # name: (coal cost, effect)
    "mine": (40, ("coal_income", 6)),
    "insulation": (60, ("coal_upkeep", -5)),
    "hunters": (30, ("food_income", 4)),
    "stockpile": (50, ("storm_loss", -0.5)),   # halves coal lost in storms
}
ORDERS = {              # strategy = upgrade priority list
    "rush_mines": ["mine", "mine", "mine", "hunters", "insulation"],
    "insulate_first": ["insulation", "mine", "hunters", "mine", "stockpile"],
    "balanced": ["mine", "hunters", "insulation", "stockpile", "mine"],
    "turtle": ["stockpile", "insulation", "hunters", "mine", "mine"],
}
COLD = {"easy": 0.8, "normal": 1.0, "hard": 1.3}


FIRST_DRAFT = {"start_coal": 120, "base_upkeep": 18, "mine": 6, "insulation": -5,
               "hunters_cost": 30, "food_need": 7}
# Found with a small grid search over these knobs, targeting average-player
# win rates of ~95% easy / ~70% normal / ~40% hard, no dominant strategy, and
# a different best strategy on hard than on normal.
TUNED = {"start_coal": 130, "base_upkeep": 15, "mine": 5, "insulation": -7,
         "hunters_cost": 20, "food_need": 8}


def simulate(rng, strategy="balanced", player=PlayerProfile(), difficulty="normal",
             banned=frozenset(), days=30, tuning=None, score=False):
    """Returns True/False (survived), or with score=True a number: days
    survived, plus coal left over / 100 if the city survived."""
    t = dict(FIRST_DRAFT, **(tuning or {}))
    upgrades = dict(UPGRADES)
    upgrades["mine"] = (40, ("coal_income", t["mine"]))
    upgrades["insulation"] = (60, ("coal_upkeep", t["insulation"]))
    upgrades["hunters"] = (t["hunters_cost"], ("food_income", 4))
    coal, food = float(t["start_coal"]), 60.0
    stats = {"coal_income": 14, "coal_upkeep": t["base_upkeep"], "food_income": 8, "storm_loss": 1.0}
    order = ORDERS[strategy] if isinstance(strategy, str) else strategy
    queue = [u for u in order if u not in banned]
    cold = COLD[difficulty]
    for day in range(days):
        # time budget: one upgrade attempt per 40 actions (APM * 1 min of planning)
        attempts = max(1, player.actions_in(60) // 40)
        for _ in range(attempts):
            if not queue:
                break
            # decision quality: sometimes the player picks a random upgrade instead
            pick = queue[0] if rng.random() < player.effective_decision_quality() else rng.choice(queue)
            cost, (stat, delta) = upgrades[pick]
            if coal >= cost + 20:           # keep a safety margin
                coal -= cost
                stats[stat] += delta
                queue.remove(pick)
        # economy tick; cold grows over the month
        upkeep = max(4, stats["coal_upkeep"]) * cold * (1 + day / 40)
        coal += stats["coal_income"] - upkeep
        food += stats["food_income"] - t["food_need"]
        # chance event: storm, and a reaction check to save the coal piles
        if rng.random() < 0.15 * cold:
            if not player.reacts_in_time(window_ms=320, rng=rng, n_choices=2):
                coal -= 35 * stats["storm_loss"]
        if coal < 0 or food < 0:
            return day if score else False
    return days + max(0.0, coal) / 100 if score else True


def report(tuning, label, players):
    sim = lambda rng, **k: simulate(rng, tuning=tuning, **k)  # noqa: E731
    grid = strategy_grid(sim, list(ORDERS), players, list(COLD), n=1500)
    print(f"\n=== {label} ===")
    cols = [(p.name, d) for d in COLD for p in players]
    print(f"{'':16}" + "".join(f"{p[:4]}/{d[:4]:<6}" for p, d in cols))
    for s in ORDERS:
        print(f"{s:16}" + "".join(f"{grid[(s, p, d)]['rate']:<11.2f}" for p, d in cols))
    best = best_by_cell(grid)
    for d in COLD:
        print(f"  best on {d:7} (average player): {', '.join(best[('average', d)])}")
    print("  dominant everywhere:", dominant_strategies(grid) or "none (choices matter)")
    rp = restricted_play(sim, {"strategy": "balanced", "player": players[1], "difficulty": "normal"},
                         {f"no {u}": {"banned": frozenset({u})} for u in UPGRADES}, n=3000)
    print("  restricted play (average, normal, balanced build):")
    for k, r in rp.items():
        print(f"    {k:14} win {r['rate']:.2f} [{r['low']:.2f}, {r['high']:.2f}]  drop {r['drop']:+.2f}")
    for d in COLD:
        sk = skill_share(sim, players, n=3000, strategy="insulate_first", difficulty=d)
        print(f"  skill share on {d:7} {sk['skill_share']:.2f}  ("
              + ", ".join(f"{p.name} {sk[p.name]:.2f}" for p in players) + ")")


def time_modes(tuning, players, difficulty="hard", strategy="insulate_first"):
    """Same game, different time rules: real time, slow motion, pause."""
    sim = lambda rng, **k: simulate(rng, tuning=tuning, **k)  # noqa: E731
    modes = {"real time": {}, "slow-mo x0.5": {"game_speed": 0.5},
             "manual pause": {"pause": "manual"}, "auto pause": {"pause": "auto"}}
    print(f"\n=== Thinking time: {strategy} on {difficulty} ===")
    print(f"{'':14}" + "".join(f"{p.name:>9}" for p in players) + "   skill share")
    for label, change in modes.items():
        variants = [replace(p, **change) for p in players]
        sk = skill_share(sim, variants, n=3000, strategy=strategy, difficulty=difficulty)
        print(f"{label:14}" + "".join(f"{sk[v.name]:>9.2f}" for v in variants)
              + f"   {sk['skill_share']:.2f}")


def demo_calibration(players):
    """Recover known truth from synthetic logs, as you would from telemetry."""
    import math
    import random
    rng = random.Random(7)
    print("\n=== Calibration (synthetic logs with known answers) ===")
    rts = [rng.lognormvariate(math.log(280), 0.3) for _ in range(400)]
    r = fit_reaction(rts)
    print(f"  reaction: true 280 ms / 0.30 -> fitted {r['reaction_ms']:.0f} ms / {r['reaction_spread']:.2f}")
    ts = [rng.uniform(0.2, 12) for _ in range(800)]
    true_q = lambda t: 0.9 - (0.9 - 0.25) * math.exp(-t / 2.5)  # noqa: E731
    ys = [1 if rng.random() < true_q(t) else 0 for t in ts]
    d = fit_decision_curve(ts, ys)
    print(f"  decisions: true ceiling 0.90, tau 2.5 s -> fitted {d['decision_ceiling']:.2f}, {d['tau_s']:.1f} s")
    # pretend playtests: average players' real win rates per difficulty
    observed = {"easy": (57, 60), "normal": (44, 60), "hard": (20, 60)}
    grid = {"base_upkeep": [14, 15, 16, 17], "start_coal": [120, 130, 140]}
    sim = lambda rng, **k: simulate(rng, **k)  # noqa: E731
    fits = calibrate_model(sim, observed, grid, n=400,
                           make_kwargs=lambda cell, tun: {"tuning": dict(TUNED, **tun), "difficulty": cell,
                                                          "strategy": "insulate_first", "player": players[1]})
    print(f"  model fit to playtest win rates {observed}: best {fits[0][1]} (log-lik {fits[0][0]:.1f})")


def demo_exploit_search(tuning, player, difficulty="hard"):
    sim = lambda rng, **k: simulate(rng, tuning=tuning, **k)  # noqa: E731
    found = search_strategies(sim, lambda rng: [rng.choice(list(UPGRADES)) for _ in range(5)],
                              mutate_sequence(list(UPGRADES)), n_eval=200, generations=20,
                              player=player, difficulty=difficulty)
    listed = {s: monte_carlo_winrate(sim, 2000, 5, strategy=s, player=player, difficulty=difficulty)["rate"]
              for s in ORDERS}
    print(f"\n=== Exploit search ({player.name}, {difficulty}) ===")
    print("  best listed:", max(listed.items(), key=lambda t: t[1]))
    for rate, strat in found[:3]:
        print(f"  found {rate:.2f}: {strat}")


def demo_sensitivity(tuning, player, difficulty="hard"):
    sim = lambda rng, **k: simulate(rng, **k)  # noqa: E731
    rows = sensitivity(sim, tuning, change=0.10, n=3000, strategy="insulate_first",
                       player=player, difficulty=difficulty)
    print(f"\n=== Sensitivity (+/-10%, {player.name}, {difficulty}, insulate_first) ===")
    for r in rows:
        flag = "  FRAGILE" if abs(r["elasticity"]) > 2 else ""
        print(f"  {r['param']:12} {r['down']:.2f} <- {r['base']:.2f} -> {r['up']:.2f}"
              f"   elasticity {r['elasticity']:+.1f}{flag}")


def demo_learning(tuning):
    novice = PlayerProfile("novice", reaction_ms=360, apm=35, decision_quality=0.5, decision_ceiling=0.7)
    expert = PlayerProfile("expert", reaction_ms=190, apm=160, decision_quality=0.95, decision_ceiling=0.99)
    sim = lambda rng, **k: simulate(rng, tuning=tuning, score=True, **k)  # noqa: E731
    print("\n=== Learning curve, insulate_first (score = days survived + leftover coal/100) ===")
    for d in COLD:
        curve = learning_curve(sim, novice, expert, n=800, score=True, strategy="insulate_first", difficulty=d)
        m = mastery_profile(curve, early_target=29.0)
        print(f"  {d:7} " + " ".join(f"{c['value']:5.1f}" for c in curve))
        print(f"          floor {m['floor']:.1f}, reaches 29+ days at session {m['sessions_to_target']}, "
              f"late gain {m['late_gain']:+.2f}, levels off at session {m['saturation_session']}")
    ladder = [learner_at(novice, expert, p, f"{p:.1f}") for p in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    for d in COLD:
        ch = skill_chain_length(sim, ladder, n=1500, score=True, strategy="insulate_first", difficulty=d)
        print(f"  skill chain on {d:7}: {ch['chain_length']} of {len(ladder) - 1} steps distinguishable")


if __name__ == "__main__":
    players = [PlayerProfile("fast", reaction_ms=200, apm=120, decision_quality=0.95),
               PlayerProfile("average", reaction_ms=260, apm=70, decision_quality=0.8),
               PlayerProfile("slow", reaction_ms=340, apm=40, decision_quality=0.6)]
    report(FIRST_DRAFT, "First draft", players)
    report(TUNED, "Tuned", players)
    time_modes(TUNED, players)
    demo_calibration(players)
    demo_exploit_search(TUNED, players[1])
    demo_sensitivity(TUNED, players[1])
    demo_learning(TUNED)
    if "--charts" in sys.argv:
        from balance_tools import plot_strategy_grid, plot_series
        sim = lambda rng, **k: simulate(rng, tuning=TUNED, **k)  # noqa: E731
        grid = strategy_grid(sim, list(ORDERS), players, list(COLD), n=800)
        print("\nCharts:", plot_strategy_grid(grid, "strategy_grid.png", "Tuned: win rate by strategy"))
        novice = PlayerProfile("novice", reaction_ms=360, apm=35, decision_quality=0.5, decision_ceiling=0.7)
        expert = PlayerProfile("expert", reaction_ms=190, apm=160, decision_quality=0.95, decision_ceiling=0.99)
        ssim = lambda rng, **k: simulate(rng, tuning=TUNED, score=True, **k)  # noqa: E731
        curves = {d: [c["value"] for c in learning_curve(ssim, novice, expert, n=500, score=True,
                                                          strategy="insulate_first", difficulty=d)] for d in COLD}
        sessions = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
        print("       ", plot_series(curves, "learning_curves.png", "Learning curve by difficulty",
                                     "sessions played", "score", x=sessions))
