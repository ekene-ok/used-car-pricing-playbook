"""The made-up used-car market: how cars are valued and how likely they are to sell each week at a given price.

Only generate_data.py and evaluate.py use the true demand numbers below. The pricing rules are chosen from
what the sales history shows (estimate_demand.py), the way a real team would have to do it.
"""
import numpy as np
import pandas as pd

SEGMENTS = ["Compact", "Sedan", "SUV", "Truck", "Luxury"]
MIX = [0.24, 0.24, 0.30, 0.13, 0.09]
VALUE = [15500, 18500, 26500, 34000, 41000]        # average market price, $
LOSS_PER_WEEK = [0.0025, 0.003, 0.003, 0.0025, 0.0055]  # value lost each week
SPREAD = [0.145, 0.13, 0.125, 0.12, 0.13]          # expected gap between market price and what we paid
BASE = [-1.05, -1.55, -1.20, -1.75, -2.25]         # weekly chance of selling at market price (log odds)
SENS = [19.0, 17.0, 14.0, 12.0, 9.0]               # how fast that chance falls as price rises above market
FATIGUE = 0.07                                     # each week listed makes a sale slightly less likely
HOLD_PER_WEEK = 95.0                               # financing, storage and insurance, $ per car
WHOLESALE_FEE, EXPORT_FEE = 350.0, 900.0
LOT_SLOTS = 600          # parking spots
CARS_ON_OFFER = 8000     # cars the buying team can bring in a year
MAX_WEEKS = 26


def make_cars(n, rng):
    s = rng.choice(5, n, p=MIX)
    value = np.array(VALUE)[s] * np.exp(rng.normal(0, 0.22, n))
    paid = value * (1 - np.array(SPREAD)[s] - rng.normal(0, 0.035, n))
    recon_est = np.clip(rng.gamma(5, 170, n), 250, None)
    recon = recon_est * np.exp(rng.normal(0.10, 0.25, n))       # repairs run over the estimate on average
    wholesale = value * np.clip(rng.normal(0.865, 0.03, n), 0.75, 0.95)
    wanted = rng.random(n) < np.array([0.02, 0.03, 0.18, 0.30, 0.10])[s]
    export = np.where(wanted, value * rng.normal(0.985, 0.03, n), 0.0)
    return pd.DataFrame({"segment": np.array(SEGMENTS)[s], "market_value": value.round(0), "paid": paid.round(0),
                         "recon_estimate": recon_est.round(0), "recon_actual": recon.round(0),
                         "wholesale_offer": wholesale.round(0), "export_offer": export.round(0)})


def true_weekly_chance(seg_idx, ratio, week, demand=1.0):
    z = np.array(BASE)[seg_idx] - np.array(SENS)[seg_idx] * (ratio - 1) - FATIGUE * week
    return demand / (1 + np.exp(-z))


def price_ratio(day0, drop, every, week):
    """Listed price as a share of the car's current market value: day-0 ratio, less one drop every few weeks."""
    return day0 - drop * (week // every)


def run_retail(cars, day0, drop, every, exit_week, rng, demand=1.0):
    """List each car until it sells or reaches exit_week, then wholesale it. Arrays are per car. Returns outcomes."""
    n = len(cars); s = cars.segment.map({k: i for i, k in enumerate(SEGMENTS)}).to_numpy()
    loss = np.array(LOSS_PER_WEEK)[s]; v = cars.market_value.to_numpy(float)
    left = np.ones(n, bool); weeks = np.zeros(n); got = np.zeros(n); how = np.full(n, "Wholesale", object)
    for w in range(MAX_WEEKS):
        out = left & (w >= exit_week)
        got[out] = cars.wholesale_offer.to_numpy()[out] * (1 - loss[out]) ** w - WHOLESALE_FEE
        weeks[out] = w + 1; left &= ~out
        r = price_ratio(day0, drop, every, w)
        sold = left & (rng.random(n) < true_weekly_chance(s, r, w, demand))
        got[sold] = (v * (1 - loss) ** w * r)[sold]; weeks[sold] = w + 1; how[sold] = "Retail"; left &= ~sold
        if not left.any(): break
    if left.any():
        got[left] = cars.wholesale_offer.to_numpy()[left] * (1 - loss[left]) ** MAX_WEEKS - WHOLESALE_FEE; weeks[left] = MAX_WEEKS + 1
    profit = got - cars.paid - cars.recon_actual - HOLD_PER_WEEK * weeks
    return pd.DataFrame({"channel": how, "weeks": weeks, "received": got, "profit": profit})
