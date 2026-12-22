"""Run everything in order: data, queries, pricing rules, evaluation. Then: python src/make_charts.py"""
from pathlib import Path
import duckdb
import generate_data, pricing_rules, evaluate

ROOT = Path(__file__).resolve().parents[1]


def queries():
    con = duckdb.connect(); (ROOT / "results").mkdir(exist_ok=True)
    con.execute(f"CREATE TABLE sales_history AS SELECT * FROM read_csv_auto('{ROOT / 'data' / 'sales_history.csv'}')")
    for f in sorted((ROOT / "sql").glob("*.sql")):
        df = con.execute(f.read_text()).df(); df.to_csv(ROOT / "results" / f"{f.stem}.csv", index=False); print(df.to_string(index=False), "\n")


if __name__ == "__main__":
    generate_data.main(); queries(); pricing_rules.main(); evaluate.main()
