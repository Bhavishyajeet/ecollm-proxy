import streamlit as st
import pandas as pd
import plotly.express as px
import requests

st.set_page_config(page_title="EcoLLM-Proxy Dashboard", layout="wide")
st.title("EcoLLM-Proxy — Dashboard")

# --- Live gateway stats ---
st.subheader("Live Gateway Stats")
try:
    live_stats = requests.get("http://127.0.0.1:8000/stats", timeout=3).json()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Requests", live_stats["total_requests"])
    col2.metric("Cache Hits", live_stats["cache_hits"])
    col3.metric("Cache Hit Rate", f"{live_stats['cache_hit_rate_percent']}%")
    col4.metric("Heavy Routed", live_stats["heavy_routed"])
except requests.exceptions.RequestException:
    st.warning("Gateway not reachable — make sure uvicorn is running on port 8000.")

st.divider()

# --- Historical benchmark results ---
st.header("Benchmark Results (Historical)")

df = pd.read_csv("eval/results_run3_final.csv")

total = len(df)
cache_hits = (df["actual_cache_behavior"] == "hit").sum()
hit_rate = cache_hits / total * 100

col1, col2, col3 = st.columns(3)
col1.metric("Total Queries", total)
col2.metric("Cache Hits", int(cache_hits))
col3.metric("Cache Hit Rate", f"{hit_rate:.1f}%")

st.subheader("Routing Breakdown")
route_counts = df["actual_route"].value_counts().reset_index()
route_counts.columns = ["route", "count"]
fig1 = px.bar(route_counts, x="route", y="count", color="route")
st.plotly_chart(fig1, use_container_width=True)

st.subheader("Similarity Score Distribution")
fig2 = px.histogram(df, x="similarity", nbins=20, color="expected_cache_behavior")
st.plotly_chart(fig2, use_container_width=True)

st.subheader("Raw Results")
st.dataframe(df, use_container_width=True)