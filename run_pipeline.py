"""
SupplyPulse AI — Full Pipeline Orchestrator
==============================================
Runs the entire pipeline end-to-end:
  1. Data ingestion (synthetic)
  2. GPU ETL (or CPU fallback)
  3. Risk scoring
  4. Gemini briefing generation

Usage:
    python run_pipeline.py --local           # local CSV mode (no GCP needed)
    python run_pipeline.py                   # BigQuery mode (requires GCP setup)
    python run_pipeline.py --local --ui      # also launch Streamlit after pipeline
"""

import argparse
import subprocess
import os
import sys
import time
from pathlib import Path

# Configure stdout and stderr to use UTF-8 to prevent encoding issues in Windows terminal
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent


def run_step(name: str, cmd: list, cwd: str = None):
    """Run a pipeline step and report timing."""
    print(f"\n{'=' * 60}")
    print(f"  Step: {name}")
    print(f"{'=' * 60}")
    t0 = time.time()
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        cmd,
        cwd=cwd or str(ROOT_DIR),
        capture_output=False,
        env=env,
    )
    elapsed = time.time() - t0
    status = "[SUCCESS]" if result.returncode == 0 else "[FAILED]"
    print(f"\n{status}  {name} -- {elapsed:.1f}s (exit code {result.returncode})")
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="SupplyPulse AI -- Full Pipeline")
    parser.add_argument("--local", action="store_true", help="Run in local CSV mode (no GCP)")
    parser.add_argument("--rows", type=int, default=500000, help="Synthetic shipment rows")
    parser.add_argument("--ui", action="store_true", help="Launch Streamlit UI after pipeline")
    parser.add_argument("--skip-ingest", action="store_true", help="Skip data ingestion step")
    args = parser.parse_args()

    mode_flag = ["--local"] if args.local else []
    upload_flag = ["--skip-upload"] if args.local else []
    python = sys.executable

    print("+-----------------------------------------------------------+")
    print("|         SupplyPulse AI -- Full Pipeline Run               |")
    print("+-----------------------------------------------------------+")
    print(f"  Mode: {'LOCAL' if args.local else 'BIGQUERY'}")
    print(f"  Rows: {args.rows:,}")

    t_total = time.time()
    errors = []

    # Step 1: Ingest
    if not args.skip_ingest:
        rc = run_step(
            "Data Ingestion",
            [python, "-m", "pipeline.ingest", "--rows", str(args.rows)] + upload_flag,
        )
        if rc != 0:
            errors.append("Ingestion")

    # Step 2: GPU ETL
    rc = run_step(
        "GPU-Accelerated ETL (RAPIDS/cuDF)",
        [python, "-m", "pipeline.rapids_etl"] + mode_flag,
    )
    if rc != 0:
        errors.append("GPU ETL")

    # Step 3: CPU ETL (benchmark)
    rc = run_step(
        "CPU Baseline ETL (pandas)",
        [python, "-m", "pipeline.cpu_etl"] + mode_flag,
    )
    if rc != 0:
        errors.append("CPU ETL")

    # Step 4: Risk Scoring
    rc = run_step(
        "Risk Scoring",
        [python, "-m", "pipeline.risk_scorer"] + mode_flag,
    )
    if rc != 0:
        errors.append("Risk Scoring")

    # Step 5: Gemini Briefing
    rc = run_step(
        "Gemini Briefing Generation",
        [python, "-m", "agent.briefing"] + mode_flag,
    )
    if rc != 0:
        errors.append("Briefing")

    # Summary
    total_time = time.time() - t_total
    print(f"\n{'=' * 60}")
    print(f"  PIPELINE COMPLETE -- Total time: {total_time:.1f}s")
    if errors:
        print(f"  Steps with errors: {', '.join(errors)}")
    else:
        print(f"  All steps completed successfully!")
    print(f"{'=' * 60}")

    # Optional: Launch UI
    if args.ui:
        print(f"\n🚀  Launching Streamlit UI …")
        subprocess.Popen(
            [python, "-m", "streamlit", "run", str(ROOT_DIR / "ui" / "streamlit" / "app.py")],
            cwd=str(ROOT_DIR),
        )
        print("   Dashboard available at http://localhost:8501")


if __name__ == "__main__":
    main()
