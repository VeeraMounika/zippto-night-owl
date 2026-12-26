"""Step 2: fix time zones, city names, duplicates, test orders and refunds."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CITIES = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
          "mumbai": "Mumbai", "bombay": "Mumbai",
          "gurugram": "Gurugram", "gurgaon": "Gurugram",
          "hyderabad": "Hyderabad", "hyd": "Hyderabad"}

orders = pd.read_csv(ROOT / "01_data/raw/orders.csv")
quality, counts = [], []


def log(issue, rows, fix):
    quality.append({"issue": issue, "rows_affected": int(rows), "fix": fix})


def count(step, df):
    counts.append({"step": step, "rows": len(df), "city_names": df.city.nunique(),
                   "refund_rows": (df.status == "REFUNDED").sum(), "test_rows": df.is_test.sum()})


count("raw", orders)

# rows ending in Z are UTC, the rest are already IST
utc = orders.created_at.str.endswith("Z")
orders["order_ts"] = pd.to_datetime(orders.created_at.str.rstrip("Z"), format="mixed")
orders.loc[utc, "order_ts"] += pd.Timedelta(hours=5, minutes=30)
log("UTC and IST timestamps mixed", utc.sum(), "added 5h30m to UTC rows")

# one spelling per city
city = orders.city.str.strip().str.lower().map(CITIES)
assert city.notna().all(), "unknown city spelling"
log("City spellings", (orders.city != city).sum(), "mapped to 4 names")
orders["city"] = city
count("time and city fixed", orders)

# copies of an order match exactly once time and city are fixed
same = orders.drop_duplicates(["order_id", "order_ts", "city", "gmv", "status"])
assert same.order_id.is_unique, "duplicate copies disagree"
log("Duplicate order rows", orders.order_id.duplicated().sum(), "kept one per order_id")
orders = orders.drop_duplicates("order_id")
count("duplicates removed", orders)

log("Test orders", orders.is_test.sum(), "removed")
orders = orders[~orders.is_test]
count("test orders removed", orders)

# move each refund onto its parent order, so it takes the parent's time
refunds = orders[orders.status == "REFUNDED"]
orders = orders[orders.status != "REFUNDED"].copy()
amount = -refunds.groupby(refunds.order_id.str.removesuffix("-R")).gmv.sum()
assert amount.index.isin(orders.order_id).all(), "refund without parent order"
orders["refund_amount"] = orders.order_id.map(amount).fillna(0)
log("Refunds as negative rows", len(refunds), "attached to parent order")
log("Cancelled orders", (orders.status == "CANCELLED").sum(), "left out of delivered metrics")
count("refunds attached", orders)

(ROOT / "01_data/processed").mkdir(exist_ok=True)
orders.drop(columns="created_at").to_parquet(ROOT / "01_data/processed/orders_clean.parquet", index=False)
pd.DataFrame(quality).to_csv(ROOT / "07_output/data_quality.csv", index=False)
pd.DataFrame(counts).to_csv(ROOT / "07_output/before_after_counts.csv", index=False)
print(pd.DataFrame(quality).to_string(index=False))
