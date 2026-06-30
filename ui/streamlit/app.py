"""
SupplyPulse AI — Interactive Risk Dashboard (Streamlit)
=========================================================
Displays:
  • APAC risk heatmap (choropleth/scatter on map)
  • Top-5 supplier alerts table
  • Gemini-generated morning briefing
  • GPU vs CPU benchmark comparison chart

Usage:
    cd SupplyPulse
    streamlit run ui/streamlit/app.py
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from config.config import (
    PROJECT_ID, DATA_DIR, APAC_PORTS,
    TABLE_SUPPLIER_RISK_SCORES, TABLE_DAILY_BRIEFINGS, TABLE_BENCHMARK,
)

# ═══════════════════════════════════════════════════════════════
# Page config
# ═══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="SupplyPulse AI — Risk Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════
# Custom CSS for premium dark theme
# ═══════════════════════════════════════════════════════════════
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* Global */
    .stApp {
        font-family: 'Inter', sans-serif;
    }

    /* Hero header */
    .hero-header {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(255,255,255,0.08);
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    .hero-header h1 {
        color: #ffffff;
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .hero-header p {
        color: rgba(255,255,255,0.65);
        font-size: 1rem;
        margin: 0.5rem 0 0 0;
    }

    /* Metric cards */
    .metric-card {
        background: linear-gradient(145deg, #1a1a2e, #16213e);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.25);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 28px rgba(0,0,0,0.35);
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(90deg, #00d2ff, #3a7bd5);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        color: rgba(255,255,255,0.55);
        font-size: 0.85rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-top: 0.3rem;
    }

    /* Risk badge */
    .risk-critical { color: #ff4757; font-weight: 700; }
    .risk-high     { color: #ff6348; font-weight: 700; }
    .risk-medium   { color: #ffa502; font-weight: 600; }
    .risk-low      { color: #2ed573; font-weight: 600; }

    /* Briefing card */
    .briefing-card {
        background: linear-gradient(145deg, #0a0a1a, #141428);
        border: 1px solid rgba(100,100,255,0.12);
        border-radius: 14px;
        padding: 1.5rem 2rem;
        line-height: 1.7;
        color: rgba(255,255,255,0.85);
        box-shadow: 0 4px 24px rgba(0,0,0,0.3);
    }
    .briefing-card h3 {
        color: #7c83ff;
        margin-bottom: 1rem;
    }

    /* Section headers */
    .section-header {
        font-size: 1.3rem;
        font-weight: 700;
        color: #e0e0e0;
        margin: 1.5rem 0 0.75rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid rgba(124, 131, 255, 0.3);
    }

    /* Sidebar */
    .css-1d391kg { background: #0d1117; }

    /* Hide Streamlit branding */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
# Data loaders
# ═══════════════════════════════════════════════════════════════

@st.cache_data(ttl=300)
def load_risk_scores() -> pd.DataFrame:
    """Load risk scores from local CSV or BigQuery."""
    csv_path = DATA_DIR / "risk_scores.csv"
    if csv_path.exists():
        df = pd.read_csv(str(csv_path))
        # Merge with local suppliers registry to get supplier name and country
        suppliers_path = DATA_DIR / "suppliers.csv"
        if suppliers_path.exists():
            sups = pd.read_csv(str(suppliers_path))
            df = df.merge(sups[["supplier_id", "supplier_name", "country"]], on="supplier_id", how="left")
    else:
        try:
            from google.cloud import bigquery
            client = bigquery.Client(project=PROJECT_ID)
            # Query the latest risk scores view directly
            query = f"SELECT * FROM `{PROJECT_ID}.{BQ_DATASET}.v_latest_risk_scores`"
            df = client.query(query).to_dataframe()
        except Exception:
            df = _generate_demo_risk_scores()
    
    # Rename columns to align with app code if needed
    df = df.rename(columns={"total_risk_score": "risk_score", "risk_tier": "risk_level"})
    return df


@st.cache_data(ttl=300)
def load_briefing() -> str:
    """Load latest Gemini briefing."""
    txt_path = DATA_DIR / "briefing.txt"
    if txt_path.exists():
        return txt_path.read_text(encoding="utf-8")
    json_path = DATA_DIR / "daily_briefings.json"
    if json_path.exists():
        with open(json_path, encoding="utf-8") as f:
            return json.load(f).get("briefing_text", "No briefing available.")
    try:
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)
        rows = client.query(
            f"SELECT briefing_text FROM `{TABLE_DAILY_BRIEFINGS}` ORDER BY generated_at DESC LIMIT 1"
        ).to_dataframe()
        if len(rows) > 0:
            return rows.iloc[0]["briefing_text"]
    except Exception:
        pass
    return _generate_demo_briefing()


@st.cache_data(ttl=300)
def load_benchmark() -> pd.DataFrame:
    """Load benchmark results."""
    cpu_path = DATA_DIR / "benchmark_cpu.json"
    gpu_path = DATA_DIR / "benchmark_gpu.json"
    records = []
    for p in [cpu_path, gpu_path]:
        if p.exists():
            with open(p) as f:
                records.append(json.load(f))
    if records:
        return pd.DataFrame(records)
    # Demo data
    return pd.DataFrame([
        {"engine": "cpu_pandas", "rows_processed": 500000, "runtime_secs": 312.0},
        {"engine": "gpu_cudf",   "rows_processed": 500000, "runtime_secs": 22.0},
    ])


def _generate_demo_risk_scores() -> pd.DataFrame:
    """Generate demo risk scores for UI preview."""
    import numpy as np
    from config.config import APAC_SUPPLIERS
    rng = np.random.default_rng(42)
    rows = []
    for s in APAC_SUPPLIERS:
        score = round(rng.uniform(10, 95), 1)
        level = "CRITICAL" if score >= 75 else "HIGH" if score >= 50 else "MEDIUM" if score >= 25 else "LOW"
        rows.append({
            "supplier_id": s["id"], "supplier_name": s["name"],
            "country": s["country"], "total_risk_score": score, "risk_tier": level,
            "scored_at": datetime.utcnow().isoformat()
        })
    return pd.DataFrame(rows).sort_values("total_risk_score", ascending=False)


def _generate_demo_briefing() -> str:
    now = datetime.utcnow().strftime("%B %d, %Y")
    return f"""🌅 **SUPPLYPULSE MORNING BRIEFING** — {now}

📊 **RISK LANDSCAPE OVERVIEW**
Today's supply chain risk index is **ELEVATED** across the APAC region. Multiple suppliers show increased risk scores due to a combination of delivery delays, port congestion events, and weather-related disruptions in the South China Sea.

⚠️ **HIGH-RISK SUPPLIERS**
• **Shenzhen MicroTech** (Score: 89/100) — Typhoon season activity in Pearl River Delta. *Recommend: Raise backup PO from Taiwan ChipWorks immediately.*
• **TechVina Components** (Score: 72/100) — Port congestion at Hai Phong. *Recommend: Schedule urgent call to confirm delivery timelines.*
• **PT Nusantara Elektro** (Score: 68/100) — Regulatory changes affecting import clearance. *Recommend: Pre-clear documentation for next 2 shipments.*

🎯 **PRIORITIZED ACTIONS**
1. 🔴 **URGENT** — Activate backup PO for Shenzhen MicroTech components
2. 🟠 **HIGH** — Call TechVina to confirm week 28 delivery
3. 🟡 **MONITOR** — Track Typhoon Gaemi path updates
4. 🟢 **PLAN** — Build 2-week safety stock for critical components
"""


# ═══════════════════════════════════════════════════════════════
# Layout
# ═══════════════════════════════════════════════════════════════

def render_header():
    st.markdown("""
    <div class="hero-header">
        <h1>🛡️ SupplyPulse AI</h1>
        <p>Real-time Supply Chain Risk Intelligence for APAC Manufacturers</p>
    </div>
    """, unsafe_allow_html=True)


def render_metrics(risk_df: pd.DataFrame):
    cols = st.columns(4)
    total = len(risk_df)
    critical = len(risk_df[risk_df["risk_level"] == "CRITICAL"])
    high = len(risk_df[risk_df["risk_level"] == "HIGH"])
    avg_score = round(risk_df["risk_score"].mean(), 1)

    metrics = [
        (f"{total}", "Total Suppliers"),
        (f"{critical}", "Critical Risk"),
        (f"{high}", "High Risk"),
        (f"{avg_score}", "Avg Risk Score"),
    ]
    for col, (val, label) in zip(cols, metrics):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)


def render_risk_heatmap(risk_df: pd.DataFrame):
    st.markdown('<div class="section-header">🗺️ APAC Risk Heatmap</div>', unsafe_allow_html=True)

    # Map suppliers to port locations
    country_port = {}
    for p in APAC_PORTS:
        if p["country"] not in country_port:
            country_port[p["country"]] = p

    map_data = []
    for _, row in risk_df.iterrows():
        port = country_port.get(row["country"])
        if port:
            map_data.append({
                "supplier": row["supplier_name"],
                "risk_score": row["risk_score"],
                "risk_level": row["risk_level"],
                "lat": port["lat"],
                "lon": port["lon"],
                "country": row["country"],
            })

    map_df = pd.DataFrame(map_data)
    if len(map_df) == 0:
        st.warning("No location data available for heatmap.")
        return

    # Color scale
    color_map = {"CRITICAL": "#ff4757", "HIGH": "#ff6348", "MEDIUM": "#ffa502", "LOW": "#2ed573"}
    map_df["color"] = map_df["risk_level"].map(color_map)

    # Modern scatter_map in Plotly
    fig = px.scatter_map(
        map_df,
        lat="lat",
        lon="lon",
        size="risk_score",
        color="risk_level",
        color_discrete_map=color_map,
        hover_name="supplier",
        hover_data={"risk_score": True, "country": True, "lat": False, "lon": False},
        size_max=30,
        zoom=3,
        center={"lat": 15, "lon": 110},
        map_style="open-street-map",
        height=500,
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            bgcolor="rgba(0,0,0,0.5)",
            font=dict(color="white"),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        )
    )
    st.plotly_chart(fig, width="stretch")


def render_alerts_table(risk_df: pd.DataFrame):
    st.markdown('<div class="section-header">🚨 Top Supplier Alerts</div>', unsafe_allow_html=True)

    top5 = risk_df.head(10).copy()
    top5["Risk"] = top5.apply(
        lambda r: f"{'🔴' if r['risk_level'] == 'CRITICAL' else '🟠' if r['risk_level'] == 'HIGH' else '🟡' if r['risk_level'] == 'MEDIUM' else '🟢'} {r['risk_level']}",
        axis=1
    )
    display_df = top5[["supplier_name", "country", "risk_score", "Risk"]].rename(columns={
        "supplier_name": "Supplier",
        "country": "Country",
        "risk_score": "Score",
    })
    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
        height=400,
        column_config={
            "Score": st.column_config.ProgressColumn(
                "Score",
                min_value=0,
                max_value=100,
                format="%d",
            ),
        }
    )


def render_briefing(briefing_text: str):
    st.markdown('<div class="section-header">🤖 AI Morning Briefing (Gemini)</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="briefing-card">{briefing_text}</div>', unsafe_allow_html=True)


def render_benchmark(bench_df: pd.DataFrame):
    st.markdown('<div class="section-header">⚡ GPU vs CPU Benchmark</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        # Bar chart
        fig = go.Figure()
        colors = {"cpu_pandas": "#ff6348", "gpu_cudf": "#2ed573", "gpu_cudf_simulated": "#ffa502"}
        for _, row in bench_df.iterrows():
            fig.add_trace(go.Bar(
                x=[row["engine"].replace("_", " ").upper()],
                y=[row["runtime_secs"]],
                marker_color=colors.get(row["engine"], "#7c83ff"),
                text=[f"{row['runtime_secs']:.1f}s"],
                textposition="outside",
                textfont=dict(color="white", size=16, family="Inter"),
            ))
        fig.update_layout(
            title=dict(text="Pipeline Runtime (seconds)", font=dict(color="white", size=14)),
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="rgba(255,255,255,0.08)", color="white"),
            xaxis=dict(color="white"),
            height=350,
        )
        st.plotly_chart(fig, width="stretch")

    with col2:
        # Speedup metric
        if len(bench_df) >= 2:
            cpu_time = bench_df[bench_df["engine"] == "cpu_pandas"]["runtime_secs"].values
            gpu_time = bench_df[bench_df["engine"].isin(["gpu_cudf", "gpu_cudf_simulated"])]["runtime_secs"].values
            if len(cpu_time) > 0 and len(gpu_time) > 0 and gpu_time[0] > 0:
                speedup = cpu_time[0] / gpu_time[0]
                rows_processed = bench_df["rows_processed"].max()
                st.markdown(f"""
                <div style="text-align: center; padding: 2rem;">
                    <div style="font-size: 4rem; font-weight: 800;
                                background: linear-gradient(90deg, #2ed573, #7bed9f);
                                -webkit-background-clip: text;
                                -webkit-text-fill-color: transparent;">
                        {speedup:.0f}×
                    </div>
                    <div style="color: rgba(255,255,255,0.6); font-size: 1.1rem; margin-top: 0.5rem;">
                        GPU Speed-up
                    </div>
                    <div style="color: rgba(255,255,255,0.4); font-size: 0.85rem; margin-top: 1.5rem;">
                        {int(rows_processed):,} rows processed
                    </div>
                    <div style="color: rgba(255,255,255,0.4); font-size: 0.85rem;">
                        CPU: {cpu_time[0]:.1f}s → GPU: {gpu_time[0]:.1f}s
                    </div>
                </div>
                """, unsafe_allow_html=True)


def render_sidebar():
    with st.sidebar:
        st.markdown("### ⚙️ Controls")
        st.markdown("---")
        if st.button("🔄 Refresh Data", width="stretch"):
            st.cache_data.clear()
            st.rerun()
        st.markdown("---")
        st.markdown("### 📦 Data Source")
        data_source = "Local CSV" if (DATA_DIR / "risk_scores.csv").exists() else "BigQuery"
        st.info(f"Reading from: **{data_source}**")
        st.markdown("---")
        st.markdown("### 🏗️ Tech Stack")
        st.markdown("""
        - **BigQuery** — Storage & ML
        - **RAPIDS cuDF** — GPU ETL
        - **Gemini** — AI Briefing
        - **Streamlit** — Dashboard
        - **Cloud Storage** — Data Lake
        """)
        st.markdown("---")
        st.markdown(
            '<p style="color: rgba(255,255,255,0.3); font-size: 0.75rem; text-align: center;">'
            'SupplyPulse AI v1.0 — Google Cloud Hackathon 2026</p>',
            unsafe_allow_html=True
        )


# ═══════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════

def main():
    render_sidebar()
    render_header()

    # Load data
    risk_df = load_risk_scores()
    briefing = load_briefing()
    bench_df = load_benchmark()

    # KPI metrics row
    render_metrics(risk_df)
    st.markdown("<br>", unsafe_allow_html=True)

    # Two-column layout: map + alerts
    col_map, col_alerts = st.columns([3, 2])
    with col_map:
        render_risk_heatmap(risk_df)
    with col_alerts:
        render_alerts_table(risk_df)

    st.markdown("<br>", unsafe_allow_html=True)

    # Briefing
    render_briefing(briefing)

    st.markdown("<br>", unsafe_allow_html=True)

    # Benchmark
    render_benchmark(bench_df)

    # Risk distribution chart
    st.markdown('<div class="section-header">📊 Risk Distribution</div>', unsafe_allow_html=True)
    fig_hist = px.histogram(
        risk_df, x="risk_score", nbins=20,
        color="risk_level",
        color_discrete_map={"CRITICAL": "#ff4757", "HIGH": "#ff6348", "MEDIUM": "#ffa502", "LOW": "#2ed573"},
        labels={"risk_score": "Risk Score", "risk_level": "Risk Level"},
    )
    fig_hist.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="rgba(255,255,255,0.08)", color="white", title="Supplier Count"),
        xaxis=dict(color="white"),
        legend=dict(bgcolor="rgba(0,0,0,0.5)", font=dict(color="white")),
        height=350,
    )
    st.plotly_chart(fig_hist, width="stretch")


if __name__ == "__main__":
    main()
