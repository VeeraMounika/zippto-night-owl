"""Bonus: do night users order more in the day, and a 4-week night forecast."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_parquet(ROOT / "01_data/processed/orders.parquet")
df = df[df.status == "DELIVERED"]
night = df[df.night & df.since_launch]

# day orders per user, before and after launch
users = pd.read_csv(ROOT / "01_data/raw/experiment_assignment.csv").set_index("customer_id")
users["night_user"] = users.index.isin(night.customer_id)
day = df[~df.night]
users["before"] = day[~day.since_launch].groupby("customer_id").size()
users["after"] = day[day.since_launch].groupby("customer_id").size()
users = users.fillna({"before": 0, "after": 0})
halo = users.groupby("night_user")[["before", "after"]].mean()
halo["change"] = halo.after - halo.before
halo.round(4).to_csv(ROOT / "07_output/day_halo.csv")
print(halo.round(3))

# forecast: average of the same weekday over the last 2 weeks
daily = night.groupby(["date", "city"]).size().unstack()


def forecast(history, days):
    by_weekday = history.tail(14).groupby(history.tail(14).index.dayofweek).mean()
    dates = pd.date_range(history.index[-1] + pd.Timedelta(days=1), periods=days)
    return by_weekday.loc[dates.dayofweek].set_axis(dates)


actual = daily.tail(14)
error = (forecast(daily.iloc[:-14], 14) - actual).abs().div(actual).stack().mean() * 100
result = forecast(daily, 28).round()
result.rename_axis("date").to_csv(ROOT / "07_output/forecast.csv")
print(f"error on last 2 weeks: {error:.1f}%")
print(result.sum())
pd.Series({"forecast_error_pct": round(error, 1)}).to_csv(ROOT / "07_output/forecast_error.csv", header=False)
