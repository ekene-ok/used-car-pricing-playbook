"""Run after src/run_all.py."""
from pathlib import Path
import json, sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from market import LOT_SLOTS, SEGMENTS, make_cars, true_weekly_chance

P = pd.read_csv(ROOT / "results" / "plan_comparison.csv")


def test_margin_steps_add_up():
    m = pd.read_csv(ROOT / "results" / "01_where_margin_goes.csv").iloc[0]
    assert abs(m.iloc[:5].sum() - m.profit_kept) <= 5


def test_no_plan_uses_more_spots_than_exist():
    assert (P.spots_used <= LOT_SLOTS + 0.01).all()


def test_playbook_wins_in_every_run_and_when_demand_drops():
    b = P[P.demand == 1].set_index("plan"); assert b.lowest_gain["Playbook"] > 0
    low = P[P.demand == 0.8].set_index("plan").annual_profit; assert low["Playbook"] == low.max()


def test_learned_demand_is_close_to_the_truth():
    coef = json.load(open(ROOT / "results" / "plans.json"))["coef"]
    for i, s in enumerate(SEGMENTS):
        b = coef[s]
        for r in (0.98, 1.03):
            learned = 1 / (1 + np.exp(-(b[0] + b[1] * (r - 1) + b[2] * 2)))
            assert abs(learned - true_weekly_chance(np.array([i]), r, 2)[0]) < 0.03


def test_more_cars_on_offer_never_raises_prices():
    d = pd.read_csv(ROOT / "results" / "price_by_supply.csv")
    for s in SEGMENTS:
        assert d[f"{s}_day_one"].is_monotonic_decreasing
