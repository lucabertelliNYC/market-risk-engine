"""Render a static dashboard preview from the same SQLite results as Streamlit."""
from pathlib import Path
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "database" / "market_risk.db"
OUT = ROOT / "docs" / "images" / "dashboard-overview.png"


def query(sql):
    with sqlite3.connect(DB) as connection:
        return pd.read_sql_query(sql, connection)


def build():
    positions = query("select instrument, asset_class, market_value from positions")
    metrics = query("select * from risk_metrics")
    limits = query("select * from limit_breaches")
    stress = query("select scenario, sum(loss) loss from stress_results group by scenario order by loss desc")
    meta = dict(query("select key,value from run_metadata").values)
    gross = positions.market_value.abs().sum()
    hs99 = metrics[(metrics.method == "historical") & (metrics.confidence == .99)].iloc[0]
    fig = plt.figure(figsize=(16,9), facecolor="#f1f5f9")
    fig.text(.045,.945,"FRTB-Inspired Multi-Asset Market Risk Engine",fontsize=24,fontweight="bold",color="#0f3d5e")
    fig.text(.045,.91,f"Dashboard data preview | Updated {meta.get('data_end')} | USD | FRED | FRTB-inspired, not FRTB-compliant",fontsize=10,color="#64748b")
    cards = [("Gross market value",f"${gross/1e6:.2f}M"),("Historical VaR 99%",f"${hs99['var']:,.0f}"),("Expected Shortfall 99%",f"${hs99['expected_shortfall']:,.0f}"),("Internal breaches",str((limits.status=='BREACH').sum()))]
    for i,(label,value) in enumerate(cards):
        x=.045+i*.235
        fig.add_artist(FancyBboxPatch((x,.79),.21,.085,boxstyle="round,pad=0.008,rounding_size=0.012",transform=fig.transFigure,facecolor="white",edgecolor="#dbe4ee"))
        fig.text(x+.015,.84,value,fontsize=20,fontweight="bold",color="#172033")
        fig.text(x+.015,.808,label,fontsize=9,color="#64748b")
    ax1=fig.add_axes([.045,.10,.27,.60],facecolor="white")
    exposure=positions.groupby("asset_class").market_value.apply(lambda s:s.abs().sum()).sort_values()
    ax1.barh(exposure.index,exposure.values/1e6,color=["#38bdf8","#0f6b87","#f59e0b"])
    ax1.set_title("Gross exposure by asset class",loc="left",fontweight="bold",color="#172033",pad=14); ax1.set_xlabel("USD millions")
    ax2=fig.add_axes([.365,.42,.59,.28],facecolor="white")
    comparison=metrics[metrics.confidence==.99].sort_values("var")
    ax2.bar(comparison.method.str.replace("monte_carlo_","MC\n",regex=False),comparison["var"]/1000,color="#0f6b87")
    ax2.set_title("One-day VaR at 99%",loc="left",fontweight="bold",color="#172033",pad=12); ax2.set_ylabel("USD thousands")
    ax3=fig.add_axes([.365,.10,.37,.22],facecolor="white")
    top=stress.head(6).sort_values("loss")
    ax3.barh(top.scenario.str.replace("_"," "),top.loss/1000,color="#ef8354")
    ax3.set_title("Largest stress losses",loc="left",fontweight="bold",color="#172033",pad=10); ax3.set_xlabel("USD thousands")
    ax4=fig.add_axes([.77,.10,.185,.22],facecolor="white"); ax4.axis("off")
    ax4.set_title("Limits",loc="left",fontweight="bold",color="#172033",pad=10)
    for i,row in limits.iterrows():
        color="#b91c1c" if row.status=="BREACH" else "#15803d"
        ax4.text(0,1-i*.145,row.metric.replace("_"," "),fontsize=9,color="#334155",va="top")
        ax4.text(.98,1-i*.145,row.status,fontsize=9,color=color,fontweight="bold",ha="right",va="top")
    for ax in (ax1,ax2,ax3):
        ax.spines[["top","right","left"]].set_visible(False); ax.grid(axis="x",alpha=.15); ax.tick_params(labelsize=8)
    OUT.parent.mkdir(parents=True,exist_ok=True); fig.savefig(OUT,dpi=150,bbox_inches="tight",facecolor=fig.get_facecolor()); plt.close(fig); print(OUT)


if __name__ == "__main__": build()
