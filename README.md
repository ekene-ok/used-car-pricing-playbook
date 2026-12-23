# Used Car Pricing Playbook: What Price on Day One, and When Do We Let Go?

**In one line:** price cars by type, and don't put the wrong ones on the lot at all. That earns $7.5M a year from the same 600 parking spots, compared to $3.4M today.

**Want to guess first?** [Try this one in my guessing game](https://ekene-ok.github.io/#a)

Pinderlane is a made-up online used car retailer. Right now it treats every car the same: list it 3% above market, cut the price every three weeks, and wholesale whatever's left after 13 weeks. I used 9,000 made-up past sales to figure out three things: **what should each car cost on day one, when should the price drop, and which cars shouldn't be listed at all?**

## What I found

- **Most of the profit they expect never shows up.** Pinderlane expects to make $2,372 when it buys a car, and it keeps $651. The biggest loss comes from cars that never sell and go to wholesale too late
- **Cars that never sell get in the way of the ones that would.** They're 16% of the cars, but they take up 34% of the parking time and lose about $4,000 each
- **What you do on day one matters more than the price.** If you keep today's prices and just send the wrong cars to wholesale or export right away, you make $2.6M more a year. New prices on their own add $1.3M
- **Trying to make the most on every car makes you less overall.** You'd make $1,017 a car, compared to $960 with the playbook. But the cars sit longer, 1,800 fewer get sold, and you end the year $1.4M behind

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_yearly_profit_by_plan_dark.png">
  <img alt="The playbook earns $7.5M a year from the same lot, against $3.4M today" src="charts/01_yearly_profit_by_plan.png">
</picture>

**How to read it:** each bar is a year's profit from the same lot. The small text shows why: some plans make more on each car but sell fewer of them.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_who_uses_the_lot_dark.png">
  <img alt="Cars that never sell are 16% of cars but use 34% of parking time" src="charts/02_who_uses_the_lot.png">
</picture>

**How to read it:** each bar is the share of parking time used by cars that sat that long. The coloured bar is cars that never sold.

## What I'd do

1. **Sort every car on day one:** list it, wholesale it or export it. About a quarter shouldn't be listed
2. **Price by type of car.** Start SUVs 2% above market, trucks and luxury 1% above, compacts at market and sedans 2% below. Then drop one point every two weeks (three weeks for luxury)
3. **Check how full the lot is every week,** because the right price depends on it. If you're buying fewer cars and spots are sitting empty, bring prices back up
4. **Try it on a third of the cars for eight weeks** before changing everything. Look at profit per parking spot too, since profit per car only tells you half the story

## Words used here

- **Market price:** what similar cars are selling for right now
- **Wholesale:** selling to another dealer or an auction, quickly and for less
- **Parking time:** weeks a car takes up one of the 600 spots

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Results

Averages over 20 simulated years of cars the rules had never seen. Up to 8,000 cars are on offer each year.

| Plan | Profit per car | Weeks held | Turns a year | Cars a year | Yearly profit |
|---|---|---|---|---|---|
| Today's one rule | $707 | 6.4 | 8.1 | 4,842 | $3.4M |
| New prices, no routing | $608 | 4.1 | 12.8 | 7,700 | $4.7M |
| Today's prices, better routing | $872 | 4.5 | 11.6 | 6,951 | $6.1M |
| Most profit on each car | $1,017 | 5.2 | 10.0 | 6,021 | $6.1M |
| **Playbook** | **$960** | **4.0** | **13.0** | **7,800** | **$7.5M** |

The playbook beat today's rule in all 20 runs, by $3.7M to $4.5M. If demand turns out 20% lower than the history suggests, it still leads: $4.5M against $1.1M today.

### Where the expected profit goes (`sql/01_where_margin_goes.sql`)

| Step | Average per car |
|---|---|
| Expected when bought | $2,372 |
| Repairs over estimate | -$117 |
| Value lost and price cuts | -$146 |
| Wholesaled after 13 weeks | -$847 |
| Cost of holding | -$612 |
| Profit kept | $651 |

Steps are rounded, so they add to within a dollar.

### The rules (`results/pricing_rules.csv`)

| Type | Day-one price against market | Drop | Wholesale if unsold after |
|---|---|---|---|
| Compact | At market | 1 point every 2 weeks | 20 weeks |
| Sedan | 2% below | 1 point every 2 weeks | 20 weeks |
| SUV | 2% above | 1 point every 2 weeks | 20 weeks |
| Truck | 1% above | 1 point every 2 weeks | 20 weeks |
| Luxury | 1% above | 1 point every 3 weeks | 12 weeks |

20 weeks is the longest limit tested, so read it as "the limit rarely matters". Only 2% of cars reach it once poor fits are sorted out on day one.

### Prices depend on how many cars you can buy (`results/price_by_supply.csv`)

| Cars on offer a year | What a week in a spot is worth | SUV day-one price | Sedan day-one price |
|---|---|---|---|
| 6,000 or fewer | $0 | 3% above | At market |
| 8,000 | $84 | 2% above | 2% below |
| 10,000 | $181 | 1% above | 3% below |
| 11,000 | $207 | At market | 3% below |

When spots are spare, waiting for a better price costs only the holding cost. When they are full, every slow car blocks the next one. Pricing and buying should therefore plan together.

### Method

1. **Learn demand from the history** (`src/pricing_rules.py`): a logistic model per type gives the weekly chance of selling from price and weeks listed. Past prices varied by up to 4 points at random, which is what makes the effect of price measurable
2. **Score 1,512 rules per type:** 14 day-one prices, 4 drop sizes, 3 timings and 9 exit limits
3. **Make the cars fit:** a week in a spot is given a cost, raised until the year's cars fit in 600 spots. Each car goes wherever it earns most after that cost
4. **Test on new cars** (`src/evaluate.py`): results use the true demand in `src/market.py`, which the rules never see

### What this leaves out

- Real price history is rarely random. Without a price test, cars priced high may differ from the rest, and the effect of price would be misread
- Competitors don't react here, demand is steady through the year, and wholesale and export buyers take every car offered
- Financing and warranty income are left out. They would add to the value of every retail sale and favour listing more cars
- The starting rule and all costs are assumptions, so treat the dollar gains as an illustration of the method

### How to run it

```bash
pip install -r requirements.txt
python src/run_all.py       # data, queries, rules and evaluation (about a minute)
python src/make_charts.py   # charts; CHART_THEME=dark for dark versions
pytest -q tests             # 5 tests
```

### What's in the repo

- `src/` market, data, pricing rules, evaluation and charts
- `sql/` where margin goes, profit by age, results by type
- `results/` every number quoted above
- `docs/weekly_pricing_review.md` a 30-minute weekly review to keep the rules current
- `tests/` margin steps add up, the lot is never overfilled, the playbook wins, demand is learned correctly

</details>
