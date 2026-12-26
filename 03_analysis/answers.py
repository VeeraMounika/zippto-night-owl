"""The 12 business questions, one function each."""
import inspect
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_parquet(ROOT / "01_data/processed/orders.parquet")
raw = pd.read_csv(ROOT / "01_data/raw/orders.csv")
users = pd.read_csv(ROOT / "01_data/raw/experiment_assignment.csv")

done = df[df.status == "DELIVERED"]
since = done[done.since_launch]
period = since.night.map({True: "night", False: "day"})


def show(series, digits=2):
    return ", ".join(f"{k}: {v:,.{digits}f}" for k, v in series.items())


def q1():
    return f"{len(done):,}"


def q2():
    net = (since.gmv - since.refund_amount).groupby(since.city).sum()
    return show(net.sort_values(ascending=False), 0)


def q3():
    return f"{since.night.mean():.2%}"


def q4():
    return show(since.gmv.groupby(period).mean())


def q5():
    return show(since.on_time.astype(float).groupby(period).mean() * 100)


def q6():
    return show(since.margin.groupby(period).mean())


def q7():
    margin = since[since.night].groupby("city").margin.mean()
    return f"{margin.idxmin()} ({margin.min():.2f})"


def q8():
    n = since[since.night].groupby("customer_id").size()
    return f"{(n >= 2).mean():.2%}"


def q9():
    g = since.groupby(period)[["refund_amount", "gmv"]].sum()
    return show(g.refund_amount / g.gmv * 100)


def q10():
    return f"{raw.order_id.duplicated().sum():,}"


def q11():
    return f"{raw.created_at.str.endswith('Z').sum():,}"


def q12():
    orders = since[since.night].groupby("experiment_group").size()
    rate = orders / users.experiment_group.value_counts()
    lift = rate["free_delivery"] / rate["control"] - 1
    return f"{show(rate, 4)}, lift: {lift:.2%}"


QUESTIONS = {
    q1: "Delivered orders after cleaning",
    q2: "Net GMV by city since launch, ranked (Rs)",
    q3: "Night share of orders since launch",
    q4: "Average order value, night and day (Rs)",
    q5: "On-time %, night and day",
    q6: "Contribution margin per order, night and day (Rs)",
    q7: "City with the most negative night margin (Rs)",
    q8: "Night repeat rate",
    q9: "Refund rate %, night and day",
    q10: "Duplicate rows removed",
    q11: "Raw rows stamped in UTC",
    q12: "Night orders per assigned user, and lift",
}

table = pd.DataFrame([{"question": f.__name__.upper(), "title": title, "answer": f(),
                       "query": inspect.getsource(f)} for f, title in QUESTIONS.items()])
table.to_csv(ROOT / "07_output/answer_table.csv", index=False)
print(table[["question", "answer"]].to_string(index=False))
