"""Step 1: look at the raw data and print the problems in it."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
orders = pd.read_csv(ROOT / "01_data/raw/orders.csv")

checks = pd.Series({
    "raw rows": len(orders),
    "duplicate order ids": orders.order_id.duplicated().sum(),
    "city spellings": orders.city.nunique(),
    "UTC timestamps": orders.created_at.str.endswith("Z").sum(),
    "test orders": orders.is_test.sum(),
    "refund rows": (orders.status == "REFUNDED").sum(),
    "cancelled rows": (orders.status == "CANCELLED").sum(),
})
print(checks.to_string())
print(orders.city.value_counts().to_string())
