import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="EcoLLM-Proxy Dashboard", layout="wide")
st.title("EcoLLM-Proxy — Benchmark Dashboard")

df = pd.read_csv("eval/results_run3_final.csv")

# --- Top-level metrics ---
total = len(df)
cache_hits = (df["actual_cache_behavior"] == "hit").sum()
hit_rate = cache_hits / total * 100

col1, col2, col3 = st.columns(3)
col1.metric("Total Queries", total)
col2.metric("Cache Hits", int(cache_hits))
col3.metric("Cache Hit Rate", f"{hit_rate:.1f}%")

# --- Routing breakdown ---
st.subheader("Routing Breakdown")
route_counts = df["actual_route"].value_counts().reset_index()
route_counts.columns = ["route", "count"]
fig1 = px.bar(route_counts, x="route", y="count", color="route")
st.plotly_chart(fig1, use_container_width=True)

# --- Similarity score distribution ---
st.subheader("Similarity Score Distribution")
fig2 = px.histogram(df, x="similarity", nbins=20, color="expected_cache_behavior")
st.plotly_chart(fig2, use_container_width=True)

# --- Raw data table ---
st.subheader("Raw Results")
st.dataframe(df, use_container_width=True)