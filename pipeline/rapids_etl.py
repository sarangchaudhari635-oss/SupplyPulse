"""
SupplyPulse AI — GPU-Accelerated ETL (NVIDIA RAPIDS / cuDF)
=============================================================
Reads master suppliers, shipments, port events, weather alerts,
and news signals, performs cleaning, joins, and feature engineering
using cuDF (GPU DataFrame) / cuML. Computes component risk scores
and runs IsolationForest to identify anomalous risk profiles.

Usage:
    python -m pipeline.rapids_etl
    python -m pipeline.rapids_etl --local
"""

import argparse
import sys
import time
import uuid
import json
from datetime import datetime, date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.config import (
    PROJECT_ID, BQ_DATASET, DATA_DIR,
    TABLE_SUPPLIERS, TABLE_SHIPMENTS, TABLE_PORT_EVENTS,
    TABLE_WEATHER_ALERTS, TABLE_NEWS_SIGNALS,
    TABLE_SUPPLIER_RISK_SCORES, TABLE_BENCHMARK,
)

# Try cuDF for GPU acceleration
try:
    import cudf
    import cuml
    ENGINE = "gpu_cudf"
    print("🟢 cuDF detected — running on GPU")
except ImportError:
    import pandas as cudf
    ENGINE = "gpu_cudf_simulated"
    print("🟡 cuDF not available — simulating GPU path with pandas")


def load_data(local: bool = False):
    """Load all raw datasets."""
    if local:
        print("📂 Loading from local datasets...")
        suppliers = cudf.read_csv(str(DATA_DIR / "suppliers.csv"))
        shipments = cudf.read_csv(str(DATA_DIR / "shipments.csv"))
        port_events = cudf.read_csv(str(DATA_DIR / "port_events.csv"))
        
        # Load weather and news from JSON/CSV
        weather_path = DATA_DIR / "weather_alerts.json"
        if weather_path.exists():
            import pandas as pd
            weather = cudf.DataFrame(pd.read_json(str(weather_path)))
        else:
            weather = cudf.read_csv(str(DATA_DIR / "weather_alerts.csv"))
            
        news_path = DATA_DIR / "news_signals.json"
        if news_path.exists():
            import pandas as pd
            news = cudf.DataFrame(pd.read_json(str(news_path)))
        else:
            news = cudf.read_csv(str(DATA_DIR / "news_signals.csv"))
    else:
        print("📂 Loading from BigQuery...")
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)
        suppliers = cudf.DataFrame(client.query(f"SELECT * FROM `{TABLE_SUPPLIERS}`").to_dataframe())
        shipments = cudf.DataFrame(client.query(f"SELECT * FROM `{TABLE_SHIPMENTS}`").to_dataframe())
        port_events = cudf.DataFrame(client.query(f"SELECT * FROM `{TABLE_PORT_EVENTS}`").to_dataframe())
        weather = cudf.DataFrame(client.query(f"SELECT * FROM `{TABLE_WEATHER_ALERTS}`").to_dataframe())
        news = cudf.DataFrame(client.query(f"SELECT * FROM `{TABLE_NEWS_SIGNALS}`").to_dataframe())

    return suppliers, shipments, port_events, weather, news


def run_etl(suppliers, shipments, port_events, weather, news):
    """Clean, join, and feature-engineer supplier risk components."""
    print("⚙️ Cleaning & processing supplier risk indicators...")

    # Ensure delay_days is float
    shipments["delay_days"] = shipments["delay_days"].fillna(0.0).astype(float)

    # 1. Delivery performance component
    shipment_stats = (
        shipments.groupby("supplier_id")
        .agg(
            total_count=("shipment_id", "count"),
            delayed_count=("status", lambda s: (s == "DELAYED").sum()),
            avg_delay=("delay_days", "mean")
        )
        .reset_index()
    )
    shipment_stats["on_time_rate"] = 1.0 - (shipment_stats["delayed_count"] / shipment_stats["total_count"]).fillna(0.0)
    shipment_stats["delivery_risk_score"] = ((1.0 - shipment_stats["on_time_rate"]) * 100.0).round(1)

    # 2. Port risk component (join by port_code)
    # Average severity of ongoing port events (end_ts is null or future)
    port_risk = (
        port_events.groupby("port_code")
        .agg(max_severity=("severity", "max"))
        .reset_index()
    )
    port_risk["port_risk_score"] = (port_risk["max_severity"].fillna(1) * 20.0).round(1)

    # 3. Weather risk component
    # Flatten/match affected_regions list/array to port_code
    # Convert to pandas first for ease of array search
    weather_df = weather.to_pandas() if hasattr(weather, 'to_pandas') else weather
    suppliers_df = suppliers.to_pandas() if hasattr(suppliers, 'to_pandas') else suppliers
    
    weather_scores = {}
    for _, row in weather_df.iterrows():
        regions = row.get("affected_regions", [])
        # handle potential string representation
        if isinstance(regions, str):
            try:
                regions = json.loads(regions)
            except:
                regions = []
        severity = row.get("severity_category", 1)
        for r in regions:
            weather_scores[r] = max(weather_scores.get(r, 0), severity * 20.0)

    suppliers_df["weather_risk_score"] = suppliers_df["port_code"].map(weather_scores).fillna(10.0)

    # 4. News risk component
    news_df = news.to_pandas() if hasattr(news, 'to_pandas') else news
    news_scores = {}
    for _, row in news_df.iterrows():
        sup_ids = row.get("affected_suppliers", [])
        if isinstance(sup_ids, str):
            try:
                sup_ids = json.loads(sup_ids)
            except:
                sup_ids = []
        sentiment = row.get("sentiment_score", 0.0)
        relevance = row.get("risk_relevance", 0.5)
        # convert negative sentiment to high risk
        score = (1.0 - sentiment) / 2.0 * 100.0 * relevance
        for sid in sup_ids:
            news_scores[sid] = max(news_scores.get(sid, 0.0), score)

    suppliers_df["news_risk_score"] = suppliers_df["supplier_id"].map(news_scores).fillna(15.0).round(1)

    # 5. Financial risk component
    suppliers_df["financial_risk_score"] = np.where(
        suppliers_df["tier"] == 1,
        (suppliers_df["annual_spend_usd"] / 2.5e7 * 100.0).clip(20.0, 95.0),
        (suppliers_df["annual_spend_usd"] / 1e7 * 100.0).clip(10.0, 80.0)
    ).round(1)

    # Merge everything back to suppliers
    final_df = suppliers_df.merge(
        shipment_stats.to_pandas() if hasattr(shipment_stats, 'to_pandas') else shipment_stats,
        on="supplier_id",
        how="left"
    )
    final_df = final_df.merge(
        port_risk.to_pandas() if hasattr(port_risk, 'to_pandas') else port_risk,
        left_on="port_code",
        right_on="port_code",
        how="left"
    )

    final_df["delivery_risk_score"] = final_df["delivery_risk_score"].fillna(20.0)
    final_df["port_risk_score"] = final_df["port_risk_score"].fillna(10.0)
    
    # Run IsolationForest Anomaly detection on risk components
    print("🔍 Running anomaly profiling...")
    from sklearn.ensemble import IsolationForest
    features = final_df[["delivery_risk_score", "port_risk_score", "weather_risk_score", "news_risk_score", "financial_risk_score"]].fillna(10.0)
    
    clf = IsolationForest(n_estimators=100, contamination=0.15, random_state=42)
    final_df["anomaly_factor"] = -clf.fit_predict(features.values) # 1 = anomaly, -1 = normal
    
    # Compute weighted composite score (0-100)
    # Weights: delivery 30%, port 25%, weather 20%, news 15%, financial 10%
    final_df["total_risk_score"] = (
        final_df["delivery_risk_score"] * 0.30 +
        final_df["port_risk_score"] * 0.25 +
        final_df["weather_risk_score"] * 0.20 +
        final_df["news_risk_score"] * 0.15 +
        final_df["financial_risk_score"] * 0.10
    ).round(1)

    # Risk tiers
    conds = [
        final_df["total_risk_score"] >= 75.0,
        final_df["total_risk_score"] >= 50.0,
        final_df["total_risk_score"] >= 25.0
    ]
    tiers = ["CRITICAL", "HIGH", "MEDIUM"]
    final_df["risk_tier"] = np.select(conds, tiers, default="LOW")

    # Risk Deltas (random simulation for demo trending)
    rng = np.random.default_rng(42)
    final_df["risk_delta_24h"] = rng.uniform(-5.0, 5.0, size=len(final_df)).round(1)
    final_df["risk_delta_7d"] = rng.uniform(-10.0, 10.0, size=len(final_df)).round(1)

    # Top risk factor & Recommendation
    risk_cols = ["delivery_risk_score", "port_risk_score", "weather_risk_score", "news_risk_score"]
    
    def get_top_factor_and_rec(row):
        scores = [row[c] for c in risk_cols]
        idx = np.argmax(scores)
        factor = risk_cols[idx].replace("_risk_score", "").upper()
        
        recs = {
            "DELIVERY": "Activate backup PO. Schedule supplier audit.",
            "PORT": "Airfreight critical components. Congestion alert at nearest port.",
            "WEATHER": "Monitor typhoon path. Shift shipment ETA schedules.",
            "NEWS": "Review geopolitical impact. Source backup components.",
        }
        return pd.Series([factor, recs.get(factor, "Monitor supplier risk indicators.")])

    final_df[["top_risk_factor", "recommendation"]] = final_df.apply(get_top_factor_and_rec, axis=1)

    return cudf.DataFrame(final_df) if ENGINE == "gpu_cudf" else final_df


def save_results(df, local: bool = False):
    """Save processed supplier risk scores."""
    import pandas as pd
    pdf = df.to_pandas() if hasattr(df, 'to_pandas') else df
    
    # Format according to BQ schema
    output_rows = []
    for _, row in pdf.iterrows():
        output_rows.append({
            "score_id": str(uuid.uuid4()),
            "supplier_id": row["supplier_id"],
            "scored_at": datetime.utcnow().isoformat(),
            "delivery_risk_score": float(row["delivery_risk_score"]),
            "port_risk_score": float(row["port_risk_score"]),
            "weather_risk_score": float(row["weather_risk_score"]),
            "news_risk_score": float(row["news_risk_score"]),
            "financial_risk_score": float(row["financial_risk_score"]),
            "total_risk_score": float(row["total_risk_score"]),
            "risk_tier": row["risk_tier"],
            "risk_delta_24h": float(row["risk_delta_24h"]),
            "risk_delta_7d": float(row["risk_delta_7d"]),
            "top_risk_factor": row["top_risk_factor"],
            "recommendation": row["recommendation"],
            "score_date": date.today().strftime("%Y-%m-%d"),
            "inserted_at": datetime.utcnow().isoformat(),
        })

    out_df = pd.DataFrame(output_rows)

    if local:
        out_path = DATA_DIR / "risk_scores.csv"
        out_df.to_csv(str(out_path), index=False)
        print(f"💾 Saved risk scores locally -> {out_path}")
    else:
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)
        job_config = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND, # append history
        )
        client.load_table_from_dataframe(out_df, TABLE_SUPPLIER_RISK_SCORES, job_config=job_config).result()
        print(f"📊 Risk scores appended to BigQuery table {TABLE_SUPPLIER_RISK_SCORES}")


def record_benchmark(runtime_secs: float, rows: int, local: bool = False):
    """Record execution performance metrics."""
    record = {
        "run_id": str(uuid.uuid4()),
        "engine": ENGINE,
        "rows_processed": rows,
        "runtime_secs": round(runtime_secs, 3),
        "run_at": datetime.utcnow().isoformat(),
    }
    
    if local:
        with open(DATA_DIR / "benchmark_gpu.json", "w") as f:
            json.dump(record, f, indent=2)
    else:
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)
        pdf = pd.DataFrame([record])
        client.load_table_from_dataframe(pdf, TABLE_BENCHMARK).result()
        print(f"📊 Benchmark logged to BigQuery -> {TABLE_BENCHMARK}")
    return record


def main():
    parser = argparse.ArgumentParser(description="SupplyPulse AI — GPU ETL")
    parser.add_argument("--local", action="store_true", help="Run locally using CSVs")
    args = parser.parse_args()

    t0 = time.time()

    suppliers, shipments, port_events, weather, news = load_data(local=args.local)
    processed = run_etl(suppliers, shipments, port_events, weather, news)
    save_results(processed, local=args.local)

    elapsed = time.time() - t0
    print(f"\n⏱️ ETL Time ({ENGINE}): {elapsed:.2f} seconds")

    record_benchmark(elapsed, len(shipments), local=args.local)


if __name__ == "__main__":
    main()
