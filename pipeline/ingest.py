"""
SupplyPulse AI — Data Ingestion Pipeline
=========================================
Generates synthetic master supplier database, shipment tracking data,
port congestion events, weather alerts, and news sentiment signals,
saves locally as JSON/CSVs, uploads to GCS, and loads into BigQuery.

Usage:
    python -m pipeline.ingest --mode synthetic --rows 500000
    python -m pipeline.ingest --mode synthetic --rows 500000 --skip-upload
"""

import argparse
import csv
import json
import os
import sys
import uuid
import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from tqdm import tqdm

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.config import (
    PROJECT_ID, BUCKET_NAME, BQ_DATASET,
    APAC_PORTS, APAC_SUPPLIERS, PRODUCT_CATEGORIES,
    EVENT_TYPES, SHIPMENT_STATUSES,
    SYNTHETIC_SHIPMENT_ROWS, SYNTHETIC_EVENT_ROWS,
    DATA_DIR, TABLE_SUPPLIERS, TABLE_SHIPMENTS,
    TABLE_PORT_EVENTS, TABLE_WEATHER_ALERTS, TABLE_NEWS_SIGNALS,
)

# Configure stdout to use UTF-8 to prevent encoding issues in Windows terminal
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


# ═══════════════════════════════════════════════════════════════
# Synthetic data generators
# ═══════════════════════════════════════════════════════════════

def generate_suppliers_df() -> pd.DataFrame:
    """Generate a DataFrame from master supplier list."""
    rows = []
    for s in APAC_SUPPLIERS:
        rows.append({
            "supplier_id": s["id"],
            "supplier_name": s["name"],
            "country": s["country"],
            "city": s["city"],
            "lat": s["lat"],
            "lng": s["lng"],
            "port_code": s["port_code"],
            "category": s["category"],
            "tier": s["tier"],
            "annual_spend_usd": s["annual_spend_usd"],
            "contract_start": s["contract_start"],
            "contract_end": s["contract_end"],
            "is_active": True,
            "inserted_at": datetime.utcnow().isoformat(),
        })
    return pd.DataFrame(rows)


def generate_shipments(n_rows: int, seed: int = 42) -> pd.DataFrame:
    """Generate realistic synthetic APAC shipment records."""
    rng = np.random.default_rng(seed)
    print(f"Generating {n_rows:,} synthetic shipment records...")

    base_date = datetime(2025, 1, 1)
    date_range_days = 365  # 1 year of history/future

    rows = []
    for _ in tqdm(range(n_rows), desc="Shipments", unit="row"):
        supplier = random.choice(APAC_SUPPLIERS)
        origin = supplier["port_code"]
        
        # Pick destination port different from origin
        dest_ports = [p for p in APAC_PORTS if p["code"] != origin]
        dest = random.choice(dest_ports)["code"]

        scheduled_etd = base_date + timedelta(days=int(rng.integers(0, date_range_days)))
        transit_days = int(rng.integers(5, 25))
        scheduled_eta = scheduled_etd + timedelta(days=transit_days)

        # Simulate delays — heavier tail for certain supplier categories/countries
        delay_prob = 0.20
        if supplier["country"] in ["China", "Vietnam", "Indonesia"]:
            delay_prob += 0.10  # higher congestion risk

        if rng.random() < delay_prob:
            delay = round(float(rng.uniform(1.0, 15.0)), 1)
            status = "DELAYED"
        elif rng.random() < 0.02:
            delay = 0.0
            status = "CANCELLED"
        elif rng.random() < 0.30:
            delay = 0.0
            status = "IN_TRANSIT"
        else:
            delay = round(float(rng.uniform(-3.0, 0.0)), 1)  # early
            status = "DELIVERED"

        actual_etd = scheduled_etd + (timedelta(days=int(delay)) if delay > 0 and rng.random() < 0.3 else timedelta(0))
        actual_eta = scheduled_eta + timedelta(days=int(delay)) if status in ["DELIVERED", "DELAYED"] else None

        rows.append({
            "shipment_id": str(uuid.uuid4()),
            "supplier_id": supplier["id"],
            "po_number": f"PO-{rng.integers(100000, 999999)}",
            "origin_port": origin,
            "destination_port": dest,
            "vessel_imo": f"IMO{rng.integers(9000000, 9999999)}",
            "container_id": f"CNTR{rng.integers(100000, 999999)}-{rng.integers(0, 9)}",
            "commodity_code": f"{rng.integers(8500, 8548):04d}.00",
            "quantity_units": round(rng.uniform(10.0, 10000.0), 1),
            "weight_kg": round(rng.uniform(100.0, 50000.0), 1),
            "value_usd": round(rng.uniform(1000.0, 500000.0), 2),
            "scheduled_etd": scheduled_etd.isoformat(),
            "scheduled_eta": scheduled_eta.isoformat(),
            "actual_etd": actual_etd.isoformat() if status != "CANCELLED" else None,
            "actual_eta": actual_eta.isoformat() if actual_eta else None,
            "delay_days": delay,
            "status": status,
            "shipment_date": scheduled_etd.strftime("%Y-%m-%d"),
            "inserted_at": datetime.utcnow().isoformat(),
        })

    return pd.DataFrame(rows)


def generate_port_events(n_rows: int, seed: int = 99) -> pd.DataFrame:
    """Generate synthetic port congestion & disruption events."""
    rng = np.random.default_rng(seed)
    print(f"Generating {n_rows:,} disruption events...")

    base_date = datetime(2025, 1, 1)
    date_range_days = 365

    rows = []
    for _ in tqdm(range(n_rows), desc="Port Events", unit="event"):
        port = random.choice(APAC_PORTS)
        event_date = base_date + timedelta(days=int(rng.integers(0, date_range_days)))
        
        event_type = random.choice(EVENT_TYPES)
        severity = int(rng.integers(1, 6)) # 1 to 5
        avg_delay_hours = round(float(severity * rng.uniform(4.0, 24.0)), 1)

        descriptions = {
            "CONGESTION": f"High berth occupancy at {port['name']}. Yard utilization exceeds 85%.",
            "STRIKE": f"Labor dispute at {port['name']} terminals causing cargo operations standstill.",
            "CLOSURE": f"Temporary security or safety closure at {port['name']}.",
            "WEATHER": f"Heavy rains and monsoon activity limiting port efficiency at {port['name']}.",
            "CUSTOMS_DELAY": f"System upgrade causing customs processing backlog at {port['name']} checkpoint.",
        }

        ongoing = rng.random() < 0.15
        start_ts = event_date + timedelta(hours=int(rng.integers(0, 24)))
        end_ts = start_ts + timedelta(days=int(rng.integers(1, 10))) if not ongoing else None

        rows.append({
            "event_id": str(uuid.uuid4()),
            "port_code": port["code"],
            "port_name": port["name"],
            "country": port["country"],
            "event_type": event_type,
            "severity": severity,
            "start_ts": start_ts.isoformat(),
            "end_ts": end_ts.isoformat() if end_ts else None,
            "avg_delay_hours": avg_delay_hours,
            "source_url": f"https://www.maritimebulletin.net/disruption/{port['code'].lower()}",
            "description": descriptions.get(event_type, f"Logistics disruption at {port['name']}"),
            "event_date": event_date.strftime("%Y-%m-%d"),
            "inserted_at": datetime.utcnow().isoformat(),
        })

    return pd.DataFrame(rows)


def generate_weather_alerts(n_rows: int, seed: int = 101) -> pd.DataFrame:
    """Generate weather alerts (typhoons, monsoons) affecting APAC shipping lanes."""
    rng = np.random.default_rng(seed)
    print(f"Generating {n_rows:,} weather alerts...")

    base_date = datetime(2025, 1, 1)
    date_range_days = 365

    names = ["Gaemi", "Yagi", "Krathon", "Kong-rey", "Ewiniar", "Malakas", "Megi", "Chaba", "Aere", "Songda"]

    rows = []
    for _ in tqdm(range(n_rows), desc="Weather Alerts", unit="alert"):
        alert_date = base_date + timedelta(days=int(rng.integers(0, date_range_days)))
        event_type = random.choice(["TYPHOON", "CYCLONE", "MONSOON", "FLOOD"])
        severity = int(rng.integers(1, 6))

        # Sample affected ports
        affected = random.sample(APAC_PORTS, k=int(rng.integers(1, 5)))
        regions = [p["code"] for p in affected]

        center_port = affected[0]
        lat = round(center_port["lat"] + rng.uniform(-1.0, 1.0), 2)
        lng = round(center_port["lon"] + rng.uniform(-1.0, 1.0), 2)
        wind_speed = round(float(severity * rng.uniform(40.0, 60.0)), 1)

        valid_from = alert_date
        valid_to = alert_date + timedelta(days=int(rng.integers(2, 6)))

        rows.append({
            "alert_id": str(uuid.uuid4()),
            "event_name": f"{event_type.title()} {random.choice(names)}" if event_type in ["TYPHOON", "CYCLONE"] else f"{event_type.title()} Alert",
            "event_type": event_type,
            "severity_category": severity,
            "affected_regions": regions,  # List of codes
            "center_lat": lat,
            "center_lng": lng,
            "wind_speed_kmh": wind_speed,
            "forecast_path": json.dumps({"type": "LineString", "coordinates": [[lng, lat], [lng + rng.uniform(-2, 2), lat + rng.uniform(2, 4)]]}),
            "valid_from": valid_from.isoformat(),
            "valid_to": valid_to.isoformat(),
            "source": random.choice(["JMA", "JTWC", "IMD"]),
            "alert_date": alert_date.strftime("%Y-%m-%d"),
            "inserted_at": datetime.utcnow().isoformat(),
        })

    return pd.DataFrame(rows)


def generate_news_signals(n_rows: int, seed: int = 202) -> pd.DataFrame:
    """Generate AI-processed supply chain news sentiment signals."""
    rng = np.random.default_rng(seed)
    print(f"Generating {n_rows:,} news signals...")

    base_date = datetime(2025, 1, 1)
    date_range_days = 365

    headlines = [
        "Port congestion reaches critical level amid peak cargo season",
        "Labor negotiations breakdown threatens logistics strike",
        "New customs validation requirements introduced for imports",
        "Typhoon forecasting triggers flight cancellations and harbor halts",
        "Container shortages cause container freight rate hikes in Southeast Asia",
        "Geopolitical tensions impact key shipping lane routes",
        "Heavy monsoons trigger floods disrupting inland road networks",
        "Factory operations halt temporarily due to supply bottlenecks",
    ]

    rows = []
    for _ in tqdm(range(n_rows), desc="News Signals", unit="signal"):
        signal_date = base_date + timedelta(days=int(rng.integers(0, date_range_days)))
        headline = random.choice(headlines)
        
        # Draw target details
        countries = list(set([random.choice(APAC_SUPPLIERS)["country"] for _ in range(int(rng.integers(1, 3)))]))
        ports = list(set([random.choice(APAC_PORTS)["code"] for _ in range(int(rng.integers(1, 3)))]))
        suppliers = list(set([random.choice(APAC_SUPPLIERS)["id"] for _ in range(int(rng.integers(1, 3)))]))

        sentiment = round(float(rng.uniform(-1.0, 0.5)), 2)
        relevance = round(float(rng.uniform(0.1, 1.0)), 2)

        rows.append({
            "signal_id": str(uuid.uuid4()),
            "headline": headline,
            "source_name": random.choice(["Reuters Logistics", "APAC Shipping News", "SupplyChainBrain", "Bloomberg"]),
            "published_at": (signal_date + timedelta(hours=int(rng.integers(0, 24)))).isoformat(),
            "url": f"https://www.supplychainnews.net/article/{uuid.uuid4().hex[:8]}",
            "affected_countries": countries,
            "affected_ports": ports,
            "affected_suppliers": suppliers,
            "signal_type": random.choice(["GEOPOLITICAL", "LABOR", "REGULATORY", "NATURAL_DISASTER"]),
            "sentiment_score": sentiment,
            "risk_relevance": relevance,
            "gemini_summary": f"This alert flags potential logistics bottlenecks. AI Sentiment: {sentiment}.",
            "signal_date": signal_date.strftime("%Y-%m-%d"),
            "inserted_at": datetime.utcnow().isoformat(),
        })

    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════════════════════
# Upload & Load Helpers (supporting arrays/nested data for BQ)
# ═══════════════════════════════════════════════════════════════

def load_df_to_bigquery(client, table_ref: str, df: pd.DataFrame, is_repeated_fields: bool = False):
    """Load a DataFrame into BigQuery using load_table_from_dataframe."""
    from google.cloud import bigquery
    
    # Clean up dates and timestamp types so BQ loads them correctly
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    
    # If the df contains list fields (repeated fields), convert them to list type
    # and bigquery client handles lists natively when using load_table_from_dataframe
    job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()
    table = client.get_table(table_ref)
    print(f"Loaded {table.num_rows:,} rows -> {table_ref}")


# ═══════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="SupplyPulse AI — Data Ingestion")
    parser.add_argument("--mode", choices=["synthetic", "real"], default="synthetic",
                        help="Data source mode")
    parser.add_argument("--rows", type=int, default=SYNTHETIC_SHIPMENT_ROWS,
                        help="Number of shipment rows to generate")
    parser.add_argument("--events", type=int, default=SYNTHETIC_EVENT_ROWS,
                        help="Number of disruption events to generate")
    parser.add_argument("--skip-upload", action="store_true",
                        help="Skip BigQuery load (local only)")
    args = parser.parse_args()

    # ── Generate ──
    suppliers_df = generate_suppliers_df()
    shipments_df = generate_shipments(args.rows)
    events_df    = generate_port_events(args.events)
    weather_df   = generate_weather_alerts(int(max(10, args.events / 10)))
    news_df      = generate_news_signals(int(max(10, args.events / 5)))

    # ── Save locally ──
    suppliers_df.to_csv(str(DATA_DIR / "suppliers.csv"), index=False)
    shipments_df.to_csv(str(DATA_DIR / "shipments.csv"), index=False)
    events_df.to_csv(str(DATA_DIR / "port_events.csv"), index=False)
    
    # Save nested structures as JSON for local use, but CSV without list brackets if needed
    # For local mode, save as JSON too so list structures are preserved correctly
    with open(DATA_DIR / "weather_alerts.json", "w") as f:
        weather_df.to_json(f, orient="records", date_format="iso")
    with open(DATA_DIR / "news_signals.json", "w") as f:
        news_df.to_json(f, orient="records", date_format="iso")
        
    # Standard CSV fallback for local mode
    weather_df.to_csv(str(DATA_DIR / "weather_alerts.csv"), index=False)
    news_df.to_csv(str(DATA_DIR / "news_signals.csv"), index=False)

    print(f"\nSaved local datasets to {DATA_DIR}")

    if args.skip_upload:
        print("\nSkipping BigQuery load (--skip-upload flag).")
        return

    # ── Load to BigQuery ──
    print("\nLoading into BigQuery...")
    from google.cloud import bigquery
    client = bigquery.Client(project=PROJECT_ID)
    
    load_df_to_bigquery(client, TABLE_SUPPLIERS, suppliers_df)
    load_df_to_bigquery(client, TABLE_SHIPMENTS, shipments_df)
    load_df_to_bigquery(client, TABLE_PORT_EVENTS, events_df)
    load_df_to_bigquery(client, TABLE_WEATHER_ALERTS, weather_df)
    load_df_to_bigquery(client, TABLE_NEWS_SIGNALS, news_df)

    print("\nIngestion complete!")


if __name__ == "__main__":
    main()
