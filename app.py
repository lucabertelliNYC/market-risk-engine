"""Streamlit dashboard for the FRTB-inspired engine."""
from pathlib import Path
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "database" / "market_risk.db"

st.set_page_config(page_title="Multi-Asset Market Risk", page_icon="📊", layout="wide")
st.markdown("""<style>.block-container{padding-top:1.7rem}.risk-card{border:1px solid #dde3ea;border-radius:10px;padding:12px;background:#f8fafc}.stMetric{background:#f8fafc;border-radius:10px;padding:10px}</style>""", unsafe_allow_html=True)
st.title("FRTB-Inspired Multi-Asset Market Risk Engine")
st.caption("Internal demonstrative analytics — FRTB-inspired, not FRTB-compliant")

if not DB.exists():
    st.error("Database not found. Run `python -m market_risk_engine.pipeline` first.")
    st.stop()


@st.cache_data
def load(table: str) -> pd.DataFrame:
    allowed = {"positions", "risk_metrics", "stress_results", "limit_breaches", "backtest_results", "backtest_summary", "risk_attribution", "risk_attribution_asset_class", "run_metadata", "risk_factor_returns", "rolling_risk", "correlations"}
    if table not in allowed:
        raise ValueError(table)
    with sqlite3.connect(DB) as con:
        return pd.read_sql_query(f'SELECT * FROM "{table}"', con)


meta = dict(load("run_metadata")[["key", "value"]].values)
positions, metrics = load("positions"), load("risk_metrics")
gross = positions.market_value.abs().sum()
hs99 = metrics[(metrics.method == "historical") & (metrics.confidence == 0.99)].iloc[0]
st.info(f"Updated: {meta.get('extracted_at','n/a')}  |  Base currency: {meta.get('base_currency','USD')}  |  Data: {meta.get('data_start')} to {meta.get('data_end')}  |  Window: {meta.get('lookback_days')} observations  |  Primary view: Historical Simulation, 99%, one day")

tabs = st.tabs(["Portfolio Overview", "VaR & ES", "Risk Contributions", "Stress Testing", "Backtesting", "Limits & Breaches", "Model Comparison"])
with tabs[0]:
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Gross market value", f"${gross:,.0f}")
    c2.metric("Net market value", f"${positions.market_value.sum():,.0f}")
    c3.metric("1-day HS VaR 99%", f"${hs99['var']:,.0f}", f"{hs99['var']/gross:.2%} of gross")
    c4.metric("Daily volatility", f"${hs99['volatility']:,.0f}")
    exposure = positions.groupby("asset_class", as_index=False).market_value.sum()
    left,right = st.columns([1,1.4])
    left.plotly_chart(px.pie(exposure, names="asset_class", values=exposure.market_value.abs(), hole=.55, title="Gross exposure by asset class"))
    right.dataframe(positions[["instrument","asset_class","quantity","currency","market_value"]].style.format({"market_value":"${:,.0f}","quantity":"{:,.0f}"}), width="stretch", hide_index=True)
with tabs[1]:
    view = metrics[metrics.confidence.isin([.95,.975,.99])]
    st.plotly_chart(px.bar(view, x="method", y="var", color="confidence", barmode="group", title="One-day VaR by method and confidence", labels={"var":"VaR (USD)"}))
    st.dataframe(view.style.format({"confidence":"{:.1%}","var":"${:,.0f}","expected_shortfall":"${:,.0f}","volatility":"${:,.0f}"}), width="stretch", hide_index=True)
    rolling = load("rolling_risk"); rolling["date"] = pd.to_datetime(rolling.date)
    st.plotly_chart(px.line(rolling, x="date", y=["var","expected_shortfall"], title="Rolling historical risk (99%, 500 observations)", labels={"value":"USD","variable":"Measure"}))
    corr_long = load("correlations")
    corr = corr_long.pivot(index="instrument", columns="other_instrument", values="correlation")
    st.plotly_chart(px.imshow(corr, zmin=-1, zmax=1, color_continuous_scale="RdBu_r", text_auto=".2f", title="Risk-factor correlations (estimation window)"))
with tabs[2]:
    attr = load("risk_attribution")
    left,right = st.columns([1.5,1])
    left.plotly_chart(px.bar(attr.sort_values("component_var"), x="component_var", y="instrument", color="asset_class", orientation="h", title="Euler component VaR (parametric, 99%)"))
    by_asset = load("risk_attribution_asset_class")
    right.plotly_chart(px.bar(by_asset, x="asset_class", y="component_var", color="asset_class", title="Component VaR by asset class"))
    st.caption(f"Reconciliation: sum of component VaR = ${attr.component_var.sum():,.2f}. Negative components are diversification benefits.")
with tabs[3]:
    stress = load("stress_results")
    aggregate = stress.groupby("scenario", as_index=False).loss.sum().sort_values("loss", ascending=False)
    st.plotly_chart(px.bar(aggregate, x="scenario", y="loss", title="Total stress loss", labels={"loss":"Loss (USD)"}))
    selected = st.selectbox("Scenario detail", aggregate.scenario.tolist())
    detail = stress[stress.scenario == selected]
    st.plotly_chart(px.bar(detail, x="instrument", y="loss", color="asset_class", title=f"Position losses — {selected}"))
    st.warning("Stress-loss limit breached for this scenario") if detail.limit_breached.any() else st.success("Stress-loss limit not breached for this scenario")
with tabs[4]:
    bt, summary = load("backtest_results"), load("backtest_summary")
    bt["date"] = pd.to_datetime(bt.date)
    method = st.selectbox("Backtest model", sorted(bt.method.unique()))
    b = bt[bt.method == method]
    fig = go.Figure([go.Scatter(x=b.date,y=b.loss,name="Realized loss",line=dict(color="#334155")),go.Scatter(x=b.date,y=b["var"],name="Forecast VaR",line=dict(color="#ef4444")),go.Scatter(x=b.loc[b.violation==1,"date"],y=b.loc[b.violation==1,"loss"],name="Violation",mode="markers",marker=dict(color="#f59e0b",size=9))])
    fig.update_layout(title="Out-of-sample 99% VaR violations", yaxis_title="USD")
    st.plotly_chart(fig)
    st.dataframe(summary.style.format({"confidence":"{:.1%}","kupiec_violation_rate":"{:.2%}","kupiec_p_value":"{:.3f}","independence_p_value":"{:.3f}","conditional_coverage_p_value":"{:.3f}"}), width="stretch", hide_index=True)
with tabs[5]:
    limits = load("limit_breaches")
    c1,c2 = st.columns(2)
    c1.metric("Breaches", int((limits.status == "BREACH").sum()))
    c2.metric("Checks passed", int((limits.status == "OK").sum()))
    st.dataframe(limits.style.format({"value":"{:.2%}","limit_value":"{:.2%}"}).applymap(lambda v:"background-color:#fee2e2;color:#991b1b" if v=="BREACH" else "", subset=["status"]), width="stretch", hide_index=True)
    st.caption("Limits are internal demonstration thresholds, not regulatory limits.")
with tabs[6]:
    comparison = metrics[metrics.confidence == .99].copy()
    st.plotly_chart(px.scatter(comparison, x="var", y="expected_shortfall", color="method", size="volatility", title="99% model comparison", labels={"var":"VaR (USD)","expected_shortfall":"Expected Shortfall (USD)"}))
    st.markdown("Historical simulation preserves empirical tails; variance-covariance is transparent but Gaussian; Monte Carlo supports normal and Student-t innovations. All estimates use only observations available at their as-of date.")
