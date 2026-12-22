"""Charts for the README. Run after src/run_all.py. CHART_THEME=dark writes the dark versions."""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import brand_style as b

RES, OUT = ROOT / "results", ROOT / "charts"
HL, SRC = b.PROJECT["used-car-pricing-playbook"], "made-up retailer Pinderlane, 9,000 past sales and 20 simulated years"


def main():
    OUT.mkdir(exist_ok=True)
    p = pd.read_csv(RES / "plan_comparison.csv"); p = p[p.demand == 1].set_index("plan")
    order = ["Today", "Today's prices, with routing", "Most profit per car", "Playbook"]
    names = ["Today's one rule", "Today's prices, better routing", "Chase profit on each car", "The playbook"]
    q = p.loc[order]
    fig, ax = b.chart(height=4.4, label_in=2.7)
    b.titles(fig, f"The playbook earns \\${q.annual_profit['Playbook'] / 1e6:.1f}M a year from the same lot, against \\${q.annual_profit['Today'] / 1e6:.1f}M today",
             "Yearly profit after repairs and holding costs, 600 parking spots, up to 8,000 cars on offer")
    b.hbar(ax, names, list(q.annual_profit / 1e6), {3}, lambda v: f"${v:.1f}M", HL,
           sublabels=[f"{c:,.0f} cars at ${m:,.0f} each" for c, m in zip(q.cars_per_year, q.profit_per_car)])
    b.credit(fig, SRC); b.save(fig, OUT / "01_yearly_profit_by_plan.png")

    a = pd.read_csv(RES / "02_profit_by_age.csv"); last = a.iloc[-1]
    fig, ax = b.chart(height=4.6, label_in=2.4)
    b.titles(fig, f"Cars that never sell are {last.share_of_cars:.0%} of the lot's cars but use {last.share_of_spot_time:.0%} of its time",
             "Share of all parking time used, by how long the car sat (today's rule)")
    b.hbar(ax, list(a.time_on_lot), list(a.share_of_spot_time), {len(a) - 1}, lambda v: f"{v:.0%}", HL,
           sublabels=[f"{'loses' if m < 0 else 'makes'} ${abs(m):,.0f} a car" for m in a.profit_per_car])
    b.credit(fig, SRC); b.save(fig, OUT / "02_who_uses_the_lot.png")


if __name__ == "__main__":
    main()
