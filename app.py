"""
app.py - Executive BI Dashboard (Superstore 2014-2017)
STEP 4: filters + KPI cards + 3 Plotly charts + insights + CSV download.
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

# ---------- 1. Page setup (must be the first Streamlit command) ----------
st.set_page_config(page_title="Superstore BI", page_icon="📊", layout="wide")
st.title("📊 Superstore Executive BI Dashboard")


# ---------- 2. Load data (cached) ----------
@st.cache_data  # runs ONCE; later filter clicks reuse the result
def load_data():
    path = Path(__file__).parent / "data" / "superstore_clean.csv"  # relative path
    return pd.read_csv(path, parse_dates=["Order Date", "Ship Date"])


df = load_data()

# ---------- 3. Sidebar filters ----------
st.sidebar.header("🔎 Filters")
years = sorted(df["Year"].unique())
regions = sorted(df["Region"].unique())
categories = sorted(df["Category"].unique())
segments = sorted(df["Segment"].unique())

sel_years = st.sidebar.multiselect("Year", years, default=years)
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
sel_cats = st.sidebar.multiselect("Category", categories, default=categories)
sel_segments = st.sidebar.multiselect("Segment", segments, default=segments)

# Everything EXCEPT the year filter: needed to compare a year with the previous one
base = df[
    df["Region"].isin(sel_regions)
    & df["Category"].isin(sel_cats)
    & df["Segment"].isin(sel_segments)
]
# Full filtered data (year filter included): the charts will use this
filtered = base[base["Year"].isin(sel_years)]

# ---------- 4. Empty-state guard (no Python traceback for the user) ----------
if filtered.empty:
    st.warning("⚠️ No data for these filters. Please select at least one value in each filter.")
    st.stop()


# ---------- 5. KPI helpers ----------
def calc_kpis(d):
    """Return the 5 KPIs for a slice of data."""
    sales, profit = d["Sales"].sum(), d["Profit"].sum()
    return {
        "sales": sales,
        "profit": profit,
        "margin": profit / sales * 100 if sales else 0,
        "orders": d["Order ID"].nunique(),
        "ship_days": d["Ship_Days"].mean(),
    }


def pct_change(cur, prev):
    """% change vs previous period; None if there is nothing to compare with."""
    return (cur - prev) / abs(prev) * 100 if prev else None


# ---------- 6. KPI cards: latest selected year vs the year before ----------
latest = max(sel_years)
cur = calc_kpis(base[base["Year"] == latest])
prev_df = base[base["Year"] == latest - 1]
prev = calc_kpis(prev_df) if not prev_df.empty else None


def delta_pct(key):
    if prev is None:
        return None
    ch = pct_change(cur[key], prev[key])
    return f"{ch:+.1f}% vs {latest - 1}" if ch is not None else None


st.subheader(f"Key Performance Indicators — {latest}")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Sales", f"${cur['sales']:,.0f}", delta_pct("sales"))
k2.metric("Net Profit", f"${cur['profit']:,.0f}", delta_pct("profit"))
k3.metric(
    "Profit Margin",
    f"{cur['margin']:.1f}%",
    f"{cur['margin'] - prev['margin']:+.1f} pts" if prev else None,
)
k4.metric("Orders", f"{cur['orders']:,}", delta_pct("orders"))
k5.metric(
    "Avg Ship Days",
    f"{cur['ship_days']:.1f}",
    f"{cur['ship_days'] - prev['ship_days']:+.1f} days" if prev else None,
    delta_color="inverse",  # fewer days = good = green
)

# ---------- 7. Chart 1 (Trend): monthly Sales bars + Margin % line ----------
st.divider()
monthly = filtered.groupby("YearMonth", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
monthly["Margin_Pct"] = monthly["Profit"] / monthly["Sales"] * 100

fig1 = make_subplots(specs=[[{"secondary_y": True}]])  # 2 y-axes in one chart
fig1.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Sales"], name="Sales ($)", marker_color="#3B82F6"), secondary_y=False)
fig1.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %", mode="lines+markers", line=dict(color="#10B981", width=3)), secondary_y=True)
fig1.update_layout(title="Monthly Sales vs Profit Margin %", hovermode="x unified", template="plotly_dark")
fig1.update_yaxes(title_text="Sales ($)", secondary_y=False)
fig1.update_yaxes(title_text="Margin %", secondary_y=True)
st.plotly_chart(fig1)

# ---------- 8. Chart 2 (Comparison) + Chart 3 (Relationship) side by side ----------
sub = filtered.groupby(["Sub-Category", "Category"], as_index=False).agg(
    Sales=("Sales", "sum"), Profit=("Profit", "sum"), Avg_Discount=("Discount", "mean")
)
sub["Margin_Pct"] = sub["Profit"] / sub["Sales"] * 100

c1, c2 = st.columns(2)

# Chart 2: ranked horizontal bar, color = margin (a 2nd KPI through color)
fig2 = px.bar(
    sub.sort_values("Sales"), x="Sales", y="Sub-Category", orientation="h",
    color="Margin_Pct", color_continuous_scale="RdYlGn", color_continuous_midpoint=0,
    text_auto=".2s", title="Sales by Sub-Category (color = Margin %)", template="plotly_dark",
)
c1.plotly_chart(fig2)

# Chart 3: does discounting hurt profit? (one bubble per sub-category)
fig3 = px.scatter(
    sub, x="Avg_Discount", y="Margin_Pct", size="Sales", color="Category", hover_name="Sub-Category",
    trendline="ols" if len(sub) >= 3 else None, trendline_scope="overall",  # one line for all bubbles
    title="Average Discount vs Profit Margin", template="plotly_dark",
)
c2.plotly_chart(fig3)

# ---------- 9. Automated insights (if/else logic from Section 3) ----------
st.subheader("💡 Automated Insights")
worst = sub.loc[sub["Margin_Pct"].idxmin()]
if worst["Profit"] < 0:
    st.warning(
        f"⚠️ Action needed: **{worst['Sub-Category']}** is losing money — "
        f"-${abs(worst['Profit']):,.0f} profit on ${worst['Sales']:,.0f} sales ({worst['Margin_Pct']:.1f}% margin). Review discounts."
    )
else:
    st.success("✅ All sub-categories are profitable for the selected filters.")

region_sales = filtered.groupby("Region")["Sales"].sum().sort_values(ascending=False)
st.info(f"🏆 Top region: **{region_sales.index[0]}** with ${region_sales.iloc[0]:,.0f} ({region_sales.iloc[0] / region_sales.sum() * 100:.1f}% of sales).")

high, low = filtered[filtered["Discount"] >= 0.3], filtered[filtered["Discount"] < 0.3]
if not high.empty and not low.empty:
    st.info(
        f"🏷️ Orders with discount ≥ 30% have a margin of **{high['Profit'].sum() / high['Sales'].sum() * 100:.1f}%** "
        f"vs **{low['Profit'].sum() / low['Sales'].sum() * 100:.1f}%** for lower discounts."
    )

# ---------- 10. Drill-down table + CSV download ----------
with st.expander("🔍 Drill-down: view filtered rows"):
    st.dataframe(filtered.head(500))
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="superstore_filtered.csv",
    mime="text/csv",
)
