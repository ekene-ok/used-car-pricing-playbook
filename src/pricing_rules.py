"""Learn how price affects speed from the sales history, then choose rules for each type of car.

1. Demand: for each type, a logistic model of the weekly chance of selling, from listed price and weeks listed.
2. Rules: every combination of day-one price, price drop, timing and exit week, scored two ways:
   as if parking spots were free (most profit on each car), and with the year's cars having to fit on the lot.
3. Routing: retail, wholesale or export for each car, on day one.

A week in a parking spot is given a price, raised until the cars on offer just fit. That price is what a slow car really costs.
"""
from pathlib import Path
import itertools, json
import numpy as np
import pandas as pd
from market import SEGMENTS, LOSS_PER_WEEK, HOLD_PER_WEEK, WHOLESALE_FEE, EXPORT_FEE, LOT_SLOTS, CARS_ON_OFFER, price_ratio
from generate_data import TODAY

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
GRID = list(itertools.product(np.arange(0.94, 1.075, 0.01).round(2), [0.0, 0.01, 0.02, 0.03], [1, 2, 3], range(4, 21, 2)))


def car_weeks(h):
    """One row per car per week listed: price ratio that week, week number, and whether it sold."""
    h = h[h.channel != "Export"]; listed = np.where(h.channel == "Retail", h.weeks_held, h.weeks_held - 1).astype(int)
    i = np.repeat(np.arange(len(h)), listed); w = np.concatenate([np.arange(k) for k in listed])
    r = price_ratio(h.day0_ratio.to_numpy()[i], TODAY["drop"], TODAY["every"], w)
    last = w == listed[i] - 1
    return pd.DataFrame({"segment": h.segment.to_numpy()[i], "ratio": r, "week": w, "sold": last & (h.channel.to_numpy()[i] == "Retail")})


def fit(cw):
    X = np.column_stack([np.ones(len(cw)), cw.ratio - 1, cw.week]); y = cw.sold.to_numpy(float); b = np.zeros(3)
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ b)); b += np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), X.T @ (y - p))
    return b


def outlook(b, loss, day0, drop, every, exit_week):
    """Expected result of listing at a rule: (retail receipts and exit value as multiples, chance of exit, weeks held)."""
    alive, a, weeks = 1.0, 0.0, 0.0
    for w in range(exit_week):
        r = price_ratio(day0, drop, every, w); p = 1 / (1 + np.exp(-(b[0] + b[1] * (r - 1) + b[2] * w)))
        a += alive * p * r * (1 - loss) ** w; weeks += alive * p * (w + 1); alive *= 1 - p
    return a, alive * (1 - loss) ** exit_week, alive, weeks + alive * (exit_week + 1)


def values(cars, o, overrun):
    """Expected profit of each car by channel, using only what is known on day one."""
    a, ex, alive, weeks = o
    retail = cars.market_value * a + cars.wholesale_offer * ex - WHOLESALE_FEE * alive - cars.paid - cars.recon_estimate * overrun - HOLD_PER_WEEK * weeks
    whole = cars.wholesale_offer - WHOLESALE_FEE - cars.paid - HOLD_PER_WEEK
    export = np.where(cars.export_offer > 0, cars.export_offer - EXPORT_FEE - cars.paid - HOLD_PER_WEEK, -1e9)
    return np.column_stack([retail, whole, export]), np.array([weeks, 1.0, 1.0])


def score_table(h, coef, overrun):
    """For each type: expected profit and weeks of every car under every rule (rows are rules, columns are cars)."""
    t = {}
    for i, s in enumerate(SEGMENTS):
        c = h[h.segment == s]; o = np.array([outlook(coef[s], LOSS_PER_WEEK[i], *g) for g in GRID])
        fixed = (c.paid + c.recon_estimate * overrun).to_numpy(float)
        retail = np.outer(o[:, 0], c.market_value) + np.outer(o[:, 1], c.wholesale_offer) - (WHOLESALE_FEE * o[:, 2] + HOLD_PER_WEEK * o[:, 3])[:, None] - fixed
        other = values(c, o[0], overrun)[0][:, 1:].max(1)
        t[s] = (retail, o[:, 3], other)
    return t


def choose(t, spot_value, route=True):
    """Best rule per type when a week in a parking spot costs spot_value. Returns rules and average weeks per car."""
    rules, weeks, n = {}, 0.0, 0
    for s, (retail, wk, other) in t.items():
        r = retail - spot_value * wk[:, None]; go = r >= other - spot_value if route else np.ones_like(r, bool)
        k = np.where(go, r, other - spot_value).sum(1).argmax()
        rules[s] = GRID[k]; weeks += np.where(go[k], wk[k], 1.0).sum(); n += len(other)
    return rules, weeks / n


def fit_the_lot(t, cars_a_year, route=True):
    """Raise the value of a spot until the year's cars fit on the lot. Below that point spots are free."""
    room = LOT_SLOTS * 52 / cars_a_year
    if choose(t, 0.0, route)[1] <= room: return choose(t, 0.0, route)[0], 0.0
    lo, hi = 0.0, 3000.0
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if choose(t, mid, route)[1] > room else (lo, mid)
    return choose(t, hi, route)[0], hi


def pack(rules, spot_value, route):
    return {"spot_value": round(float(spot_value), 1), "route": route,
            "rules": {s: [float(g[0]), float(g[1]), int(g[2]), int(g[3])] for s, g in rules.items()}}


def main():
    RES.mkdir(exist_ok=True)
    h = pd.read_csv(ROOT / "data" / "sales_history.csv")
    cw = car_weeks(h); coef = {s: fit(cw[cw.segment == s]) for s in SEGMENTS}
    overrun = h.recon_actual.sum() / h.recon_estimate.sum()
    at = {s: [1 / (1 + np.exp(-(coef[s][0] + coef[s][1] * x))) for x in (-0.02, 0.0, 0.03)] for s in SEGMENTS}
    pd.DataFrame([{"segment": s, "chance_2pct_below": at[s][0], "chance_at_market": at[s][1], "chance_3pct_above": at[s][2]} for s in SEGMENTS]
                 ).round(3).to_csv(RES / "weekly_chance_of_selling.csv", index=False)
    today = {s: tuple(TODAY.values()) for s in SEGMENTS}
    t = score_table(h, coef, overrun)
    per_car, _ = choose(t, 0.0)
    playbook, lam = fit_the_lot(t, CARS_ON_OFFER)
    price_only, lam2 = fit_the_lot(t, CARS_ON_OFFER, route=False)
    plans = {"Today": pack(today, 0, False), "Most profit per car": pack(per_car, 0, True), "Playbook": pack(playbook, lam, True),
             "New prices, no routing": pack(price_only, lam2, False), "Today's prices, with routing": pack(today, lam, True)}
    json.dump({"coef": {s: list(map(float, coef[s])) for s in SEGMENTS}, "overrun": float(overrun), "plans": plans}, open(RES / "plans.json", "w"), indent=1)
    pd.DataFrame([{"plan": p, "segment": s, "day_one_price_vs_market": g[0] - 1, "drop_points": g[1], "every_weeks": g[2], "wholesale_after_weeks": g[3]}
                  for p in ("Most profit per car", "Playbook") for s, g in plans[p]["rules"].items()]).round(3).to_csv(RES / "pricing_rules.csv", index=False)
    supply = []
    for n in range(4000, 11001, 1000):
        r, v = fit_the_lot(t, n); supply.append({"cars_a_year": n, "cost_of_a_spot_week": round(v), **{f"{k}_day_one": round(g[0] - 1, 2) for k, g in r.items()}})
    pd.DataFrame(supply).to_csv(RES / "price_by_supply.csv", index=False); print(pd.DataFrame(supply).to_string())
    print(json.dumps(plans, indent=0)); print("overrun", round(overrun, 3))


if __name__ == "__main__":
    main()
