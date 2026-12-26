"""Margin per order by hour band and city, and what could fix night margin."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_parquet(ROOT / "01_data/processed/orders.parquet")
df = df[(df.status == "DELIVERED") & df.since_launch]

COLS = ["net_revenue", "rider_cost", "packaging_cost", "store_cost", "margin", "refund_amount"]


def summary(data, keys):
    g = data.groupby(keys)
    return g[COLS].mean().assign(orders=g.size()).reset_index()


table = pd.concat([summary(df, ["hour_band"]).assign(city="All"), summary(df, ["hour_band", "city"])])
table.round(2).to_csv(ROOT / "07_output/unit_economics.csv", index=False)
print(table.round(2).to_string(index=False))

# projections: charge the Rs 25 night fee to all, then run fewer stores
night = df[df.night]
users = pd.read_csv(ROOT / "01_data/raw/experiment_assignment.csv").experiment_group.value_counts()
demand = (night.experiment_group == "control").sum() / users["control"] * users.sum() / len(night)
now = night.net_revenue - night.rider_cost - night.packaging_cost
with_fee = now - night.delivery_fee + 25
orders = night.groupby("city").size()
STORE = 2300 * night.date.nunique()


def scenario(name, per_order, volume, stores):
    n = orders * volume
    margin = (n * per_order.groupby(night.city).mean() - stores * STORE).sum()
    return {"scenario": name, "margin_8_weeks": round(margin), "margin_per_order": round(margin / n.sum(), 2)}


four = pd.Series(4, index=orders.index)
two = four.copy()
two[["Gurugram", "Hyderabad"]] = 2
kept = pd.Series(demand, index=orders.index)
lost = kept.copy()
lost[["Gurugram", "Hyderabad"]] *= 0.75

scenarios = pd.DataFrame([
    scenario("As is", now, 1, four),
    scenario("Rs 25 night fee for all", with_fee, demand, four),
    scenario("Fee + 2 stores in Gurugram and Hyderabad", with_fee, kept, two),
    scenario("Same, 25% of those orders lost", with_fee, lost, two),
])
scenarios.to_csv(ROOT / "07_output/scenarios.csv", index=False)
print(scenarios.to_string(index=False))
