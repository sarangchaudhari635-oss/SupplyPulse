"""
SupplyPulse AI — Risk Scorer utility
=====================================
Reads computed risk scores and displays a summary ranking.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.config import (
    PROJECT_ID, DATA_DIR, TABLE_SUPPLIER_RISK_SCORES,
)


def main():
    parser = argparse.ArgumentParser(description="SupplyPulse AI — Risk Scorer")
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()

    if args.local:
        csv_path = DATA_DIR / "risk_scores.csv"
        if not csv_path.exists():
            csv_path = DATA_DIR / "risk_scores_cpu.csv"
        if not csv_path.exists():
            print("❌ No processed risk scores found locally. Please run rapids_etl or cpu_etl first.")
            sys.exit(1)
        risk_df = pd.read_csv(str(csv_path))
    else:
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)
        # Get latest score per supplier
        query = f"""
            SELECT * FROM `{TABLE_SUPPLIER_RISK_SCORES}`
            QUALIFY ROW_NUMBER() OVER (PARTITION BY supplier_id ORDER BY scored_at DESC) = 1
        """
        risk_df = client.query(query).to_dataframe()

    risk_df = risk_df.sort_values("total_risk_score", ascending=False)

    print(f"\n🏆 Top 5 Riskiest Suppliers (Composite Risk):")
    print(risk_df[["supplier_id", "total_risk_score", "risk_tier", "top_risk_factor", "recommendation"]].head(5).to_string(index=False))
    print(f"\n✅ Total {len(risk_df)} suppliers scored and ranked.")


if __name__ == "__main__":
    main()
