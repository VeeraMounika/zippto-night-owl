"""Free delivery against control: balance, effect with 95% CI, and novelty."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "01_data/raw"
df = pd.read_parquet(ROOT / "01_data/processed/orders.parquet")
df = df[df.status == "DELIVERED"]

# one row per assigned user
users = pd.read_csv(RAW / "experiment_assignment.csv").merge(pd.read_csv(RAW / "customers.csv"), on="customer_id")
users = users.set_index("customer_id")
users["tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(users.signup_date)).dt.days

before, after = df[~df.since_launch], df[df.since_launch]
night, day = after[after.night], after[~after.night]
night = night.assign(var_margin=night.net_revenue - night.rider_cost - night.packaging_cost)
per_user = lambda data, col: data.groupby("customer_id")[col].sum()

users["pre_orders"] = before.groupby("customer_id").size()
users["pre_gmv"] = per_user(before, "gmv")
users["night_orders"] = night.groupby("customer_id").size()
users["night_gmv"] = per_user(night, "gmv")
users["night_margin"] = per_user(night, "var_margin")
users["day_orders"] = day.groupby("customer_id").size()
users["total_margin"] = per_user(day, "margin").add(per_user(night, "var_margin"), fill_value=0)
numbers = ["pre_orders", "pre_gmv", "night_orders", "night_gmv", "night_margin", "day_orders", "total_margin"]
users[numbers] = users[numbers].fillna(0)
users["converted"] = (users.night_orders > 0).astype(int)

free = users[users.experiment_group == "free_delivery"]
control = users[users.experiment_group == "control"]

# randomisation check
checks = [("users (50/50 split)", len(control), len(free), stats.chisquare([len(control), len(free)]).pvalue),
          ("city mix", None, None, stats.chi2_contingency(pd.crosstab(users.city, users.experiment_group))[1])]
for col in ["pre_orders", "pre_gmv", "tenure_days"]:
    checks.append((col, control[col].mean(), free[col].mean(),
                   stats.ttest_ind(free[col], control[col], equal_var=False).pvalue))
checks = pd.DataFrame(checks, columns=["check", "control", "free_delivery", "p_value"])
checks.round(4).to_csv(ROOT / "07_output/experiment_checks.csv", index=False)


def row(metric, c, f, se):
    diff = f - c
    return {"metric": metric, "control": c, "free_delivery": f, "diff": diff,
            "ci_low": diff - 1.96 * se, "ci_high": diff + 1.96 * se,
            "p_value": 2 * stats.norm.sf(abs(diff / se))}


def per_user_effect(metric, col):
    se = np.sqrt(free[col].var() / len(free) + control[col].var() / len(control))
    return row(metric, control[col].mean(), free[col].mean(), se)


def per_order_effect(metric, col):
    # delta method, because orders from one user are not independent
    ratio, var = [], []
    for g in (control, free):
        r = g[col].sum() / g.night_orders.sum()
        ratio.append(r)
        var.append((g[col] - r * g.night_orders).var() / (len(g) * g.night_orders.mean() ** 2))
    return row(metric, ratio[0], ratio[1], np.sqrt(sum(var)))


effects = pd.DataFrame([
    per_user_effect("night conversion", "converted"),
    per_user_effect("night orders per user", "night_orders"),
    per_order_effect("night AOV", "night_gmv"),
    per_order_effect("night margin per order", "night_margin"),
    per_user_effect("night margin per user", "night_margin"),
    per_user_effect("day orders per user", "day_orders"),
    per_user_effect("total margin per user", "total_margin"),
])
effects.round(4).to_csv(ROOT / "07_output/experiment.csv", index=False)

# novelty: the effect week by week
weeks = night.groupby(["customer_id", "week"]).size().unstack(fill_value=0).reindex(users.index, fill_value=0)
mean = weeks.groupby(users.experiment_group).mean().T
var = weeks.groupby(users.experiment_group).var().T
size = users.experiment_group.value_counts()
weekly = pd.DataFrame({"week_since_launch": range(1, len(mean) + 1),
                       "control": mean.control.values, "free_delivery": mean.free_delivery.values})
weekly["diff"] = weekly.free_delivery - weekly.control
weekly["ci"] = 1.96 * np.sqrt(var / size).pow(2).sum(axis=1).pow(0.5).values
weekly["lift_pct"] = weekly["diff"] / weekly.control * 100
weekly.round(4).to_csv(ROOT / "07_output/experiment_weekly.csv", index=False)

# tenure differs a little between groups, so compare again within tenure bands
band = pd.qcut(users.tenure_days, 10, labels=False)
means = users.groupby([band, "experiment_group"])[["night_orders", "total_margin"]].mean()
within = means.xs("free_delivery", level=1) - means.xs("control", level=1)
print(checks.round(4).to_string(index=False))
print(effects.round(4).to_string(index=False))
print(weekly.round(4).to_string(index=False))
print("within tenure bands:", within.mul(band.value_counts(normalize=True), axis=0).sum().round(4).to_dict())
