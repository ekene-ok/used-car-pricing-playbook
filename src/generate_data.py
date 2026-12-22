"""Six months of sales history under today's one-size rule, with small random price differences between cars.

Today's rule: list every car 3% above market, cut 2 points every 3 weeks, wholesale whatever is left after 13 weeks.
Listed prices varied by up to 4 points either way, which is what lets the history show how price affects speed.
"""
from pathlib import Path
import numpy as np
from market import make_cars, run_retail

DATA = Path(__file__).resolve().parents[1] / "data"
TODAY = dict(day0=1.03, drop=0.02, every=3, exit_week=13)
N, SEED = 9000, 2026


def main():
    rng = np.random.default_rng(SEED)
    cars = make_cars(N, rng)
    day0 = (TODAY["day0"] + rng.uniform(-0.04, 0.04, N)).round(3)
    out = run_retail(cars, day0, TODAY["drop"], TODAY["every"], TODAY["exit_week"], rng)
    cars.insert(0, "car_id", np.arange(1, N + 1)); cars["day0_ratio"] = day0
    cars["channel"], cars["weeks_held"] = out.channel, out.weeks.astype(int)
    cars["amount_received"], cars["gross_profit"] = out.received.round(0), out.profit.round(0)
    DATA.mkdir(exist_ok=True); cars.to_csv(DATA / "sales_history.csv", index=False)
    print(f"{N:,} cars, ${cars.gross_profit.mean():,.0f} a car, {cars.weeks_held.mean():.1f} weeks held")


if __name__ == "__main__":
    main()
