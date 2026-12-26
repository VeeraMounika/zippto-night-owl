"""Zippto Night Owl dashboard: streamlit run 04_dashboard/app.py"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "07_output"
px.defaults.template = "plotly_dark"
px.defaults.color_discrete_sequence = ["#22d3ee", "#f472b6", "#a78bfa", "#34d399"]
st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    df = pd.read_parquet(ROOT / "01_data/processed/orders.parquet")
    return df[df.status == "DELIVERED"].astype({"on_time": float})


def show(fig):
    fig.update_layout(paper_bgcolor="#000", plot_bgcolor="#000")
    st.plotly_chart(fig, theme=None)


def summary(data, keys):
    return data.groupby(keys).agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                                  margin_per_order=("margin", "mean"), on_time=("on_time", "mean")).reset_index()


df = load()
st.title("Zippto Night Owl")

# filters
cities = st.sidebar.multiselect("City", sorted(df.city.unique()), placeholder="All")
bands = st.sidebar.multiselect("Hour band", sorted(df.hour_band.unique()), placeholder="All")
first, last = st.sidebar.slider("Week (launch = 9)", 1, int(df.week.max()), (9, int(df.week.max())))
group = st.sidebar.radio("Experiment group", ["All", "control", "free_delivery"])

data = df[df.week.between(first, last)]
if cities:
    data = data[data.city.isin(cities)]
if bands:
    data = data[data.hour_band.isin(bands)]
if group != "All":
    data = data[(data.experiment_group == group) & data.since_launch]
if data.empty:
    st.warning("No orders match these filters.")
    st.stop()

# headline numbers
repeat = (data.groupby("customer_id").size() >= 2).mean()
numbers = {"Orders": f"{len(data):,}", "GMV": f"₹{data.gmv.sum() / 1e7:.2f} Cr", "AOV": f"₹{data.gmv.mean():.1f}",
           "Margin / order": f"₹{data.margin.mean():.2f}", "Repeat rate": f"{repeat:.1%}",
           "On-time": f"{data.on_time.mean():.1%}"}
for column, (label, value) in zip(st.columns(6), numbers.items()):
    column.metric(label, value)

overview, margin, experiment, bonus = st.tabs(["Overview", "Margin", "Experiment", "Bonus"])

with overview:
    metric = st.selectbox("Metric", ["orders", "gmv", "aov", "margin_per_order", "on_time"])
    show(px.line(summary(data, "week"), x="week", y=metric, markers=True, title="By week"))
    show(px.bar(summary(data, "city"), x="city", y=metric, title="By city"))
    city = st.selectbox("Drill into city", sorted(data.city.unique()))
    in_city = data[data.city == city]
    show(px.bar(summary(in_city, "store_id"), x="store_id", y=metric, title=f"Stores in {city}"))
    store = st.selectbox("Drill into store", sorted(in_city.store_id.unique()))
    st.dataframe(in_city[in_city.store_id == store].tail(500)[
        ["order_id", "order_ts", "gmv", "delivery_fee", "delivered_minutes", "margin"]], hide_index=True)

with margin:
    table = data.pivot_table(index="hour_band", columns="city", values="margin")
    show(px.imshow(table.round(1), text_auto=True, aspect="auto", color_continuous_scale="RdBu",
                   color_continuous_midpoint=0, title="Margin per order (₹)"))

with experiment:
    st.caption("All 8 weeks and all cities. The filters do not apply here.")
    weekly = pd.read_csv(OUT / "experiment_weekly.csv")
    show(px.line(weekly, x="week_since_launch", y="diff", error_y="ci", markers=True,
                 title="Extra night orders per user from free delivery"))
    st.dataframe(pd.read_csv(OUT / "experiment.csv"), hide_index=True)

with bonus:
    st.subheader("Night forecast, next 4 weeks")
    show(px.line(pd.read_csv(OUT / "forecast.csv"), x="date",
                 y=["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"]))
    st.subheader("Day orders per user")
    st.dataframe(pd.read_csv(OUT / "day_halo.csv"), hide_index=True)

    # ask the data: pick out a metric and a grouping from the question
    st.subheader("Ask the data")
    question = st.text_input("Example: night margin by city").lower()
    if question:
        metrics = {"margin": "margin_per_order", "gmv": "gmv", "aov": "aov", "on time": "on_time", "order": "orders"}
        keys = {"city": "city", "week": "week", "hour": "hour_band", "store": "store_id", "group": "experiment_group"}
        found = next((v for k, v in metrics.items() if k in question), None)
        key = next((v for k, v in keys.items() if f"by {k}" in question), "since_launch")
        if found is None:
            st.warning("Ask about margin, GMV, AOV, on time or orders.")
        else:
            asked = df[df.since_launch]
            if "night" in question:
                asked = asked[asked.night]
            st.dataframe(summary(asked, key)[[key, found]], hide_index=True)
