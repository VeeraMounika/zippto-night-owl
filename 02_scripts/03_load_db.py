"""Step 3: join clean orders with stores, experiment and costs into the final table."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "01_data/raw"
LAUNCH = "2026-09-28"

orders = pd.read_parquet(ROOT / "01_data/processed/orders_clean.parquet")
stores = pd.read_csv(RAW / "stores.csv")
groups = pd.read_csv(RAW / "experiment_assignment.csv")[["customer_id", "experiment_group"]]
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv")
cost = json.loads((RAW / "cost_sheet.json").read_text())

orders["hour"] = orders.order_ts.dt.hour
df = (orders.merge(stores[["store_id", "night_enabled"]], on="store_id", validate="m:1")
            .merge(groups, on="customer_id", validate="m:1")
            .merge(rider, on="hour", validate="m:1"))

df["date"] = df.order_ts.dt.normalize()
df["week"] = (df.date - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
df["night"] = df.hour < 4
df["since_launch"] = df.order_ts >= LAUNCH
df["hour_band"] = pd.cut(df.hour, [-1, 3, 5, 16, 21, 23],
                         labels=["Night 00-04", "Early 04-06", "Day 06-17",
                                 "Evening 17-22", "Late 22-24"]).astype(str)

# unit costs apply to delivered orders only
done = df.status == "DELIVERED"
df["on_time"] = (df.delivered_minutes <= df.promised_minutes).where(done)
df["net_revenue"] = np.where(done, cost["gross_margin_on_goods"] * (df.gmv - df.discount) + df.delivery_fee, 0)
df["rider_cost"] = np.where(done, df.rider_cost_per_order, 0)
df["packaging_cost"] = np.where(done, cost["packaging_cost_per_order"], 0)

# night store cost is shared by the orders of that store on that night
night = done & df.night & df.since_launch
per_store_night = df[night].groupby(["store_id", "date"]).order_id.transform("size")
df["store_cost"] = 0.0
df.loc[night, "store_cost"] = cost["night_store_cost_per_store_per_night_inr"] / per_store_night

# every store-night must have an order, otherwise its cost would be lost
store_nights = stores.night_enabled.sum() * df[df.since_launch].date.nunique()
assert df[night].groupby(["store_id", "date"]).ngroups == store_nights

df["margin"] = df.net_revenue - df.rider_cost - df.packaging_cost - df.store_cost
df.drop(columns=["rider_cost_per_order", "is_test"]).to_parquet(ROOT / "01_data/processed/orders.parquet", index=False)
print("final table:", len(df), "orders")
