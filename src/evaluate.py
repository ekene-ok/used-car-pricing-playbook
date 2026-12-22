"""Try each plan on new cars the rules have never seen, 20 times over, with 600 spots and 8,000 cars on offer a year."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from market import SEGMENTS, LOSS_PER_WEEK, HOLD_PER_WEEK, WHOLESALE_FEE, EXPORT_FEE, LOT_SLOTS, CARS_ON_OFFER, make_cars, run_retail
from pricing_rules import outlook, values

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
RUNS, CARS = 20, 6000


def run(plan, cars, coef, overrun, rng, demand=1.0):
    g = cars.segment.map(plan["rules"]); a = np.array(g.tolist(), float)
    o = run_retail(cars, a[:, 0], a[:, 1], a[:, 2].astype(int), a[:, 3], rng, demand)
    o["segment"] = cars.segment.to_numpy(); o["routed"] = "Retail"
    if plan["route"]:
        for i, s in enumerate(SEGMENTS):
            m = (cars.segment == s).to_numpy(); r = plan["rules"][s]
            v, wk = values(cars[m], outlook(coef[s], LOSS_PER_WEEK[i], r[0], r[1], r[2], r[3]), overrun)
            o.loc[m, "routed"] = np.array(["Retail", "Wholesale", "Export"])[(v - plan["spot_value"] * wk).argmax(1)]
        for name, col, fee in (("Wholesale", "wholesale_offer", WHOLESALE_FEE), ("Export", "export_offer", EXPORT_FEE)):
            m = (o.routed == name).to_numpy()
            o.loc[m, "received"] = cars[col].to_numpy()[m] - fee; o.loc[m, "weeks"] = 1; o.loc[m, "channel"] = name
            o.loc[m, "profit"] = o.received[m] - cars.paid.to_numpy()[m] - HOLD_PER_WEEK
    return o


def summarise(o):
    retail = o[o.routed == "Retail"]
    cars = min(CARS_ON_OFFER, LOT_SLOTS * 52 / o.weeks.mean())
    return {"profit_per_car": o.profit.mean(), "weeks_held": o.weeks.mean(), "turns_per_year": 52 / o.weeks.mean(),
            "cars_per_year": cars, "annual_profit": cars * o.profit.mean(), "spots_used": cars * o.weeks.mean() / 52,
            "share_wholesaled_day_one": (o.routed == "Wholesale").mean(), "share_exported": (o.routed == "Export").mean(),
            "share_aged_out": ((retail.channel != "Retail").sum()) / len(o)}


def main():
    p = json.load(open(RES / "plans.json")); coef, over = p["coef"], p["overrun"]
    rows = []
    for demand in (1.0, 0.8, 1.2):
        for k in range(RUNS):
            cars = make_cars(CARS, np.random.default_rng(500 + k))
            for name, plan in p["plans"].items():
                rows.append({"demand": demand, "run": k, "plan": name, **summarise(run(plan, cars, coef, over, np.random.default_rng(900 + k), demand))})
    d = pd.DataFrame(rows); d.round(4).to_csv(RES / "all_runs.csv", index=False)
    m = d.groupby(["demand", "plan"]).mean(numeric_only=True).drop(columns="run").reset_index()
    base = d[d.demand == 1]; t = base[base.plan == "Today"].set_index("run").annual_profit
    gain = base.set_index("run").groupby("plan").annual_profit.apply(lambda x: (x - t).agg(["min", "max"]).tolist())
    m["lowest_gain"] = [gain[q][0] if dd == 1 else np.nan for q, dd in zip(m.plan, m.demand)]
    m["highest_gain"] = [gain[q][1] if dd == 1 else np.nan for q, dd in zip(m.plan, m.demand)]
    m.round(4).to_csv(RES / "plan_comparison.csv", index=False)
    print(m[["demand", "plan", "profit_per_car", "weeks_held", "turns_per_year", "cars_per_year", "annual_profit", "spots_used", "share_wholesaled_day_one", "share_exported", "share_aged_out", "lowest_gain", "highest_gain"]].round(3).to_string())


if __name__ == "__main__":
    main()
