#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════
# SupplyPulse AI — Side-by-Side Benchmark Runner
# ═══════════════════════════════════════════════════════════════
# Runs both GPU (cuDF) and CPU (pandas) ETL pipelines and prints
# the timings side-by-side. Use during the demo presentation.
#
# Usage:
#   bash pipeline/benchmark.sh              # BigQuery mode
#   bash pipeline/benchmark.sh --local      # local CSV mode
# ═══════════════════════════════════════════════════════════════

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

MODE="${1:---local}"

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║     SupplyPulse AI — GPU vs CPU Benchmark                ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# ── Step 1: Ensure data exists ──
if [ "$MODE" = "--local" ]; then
    if [ ! -f "$PROJECT_DIR/data/raw_shipments.csv" ]; then
        echo "📦  No local data found. Running ingestion first …"
        python -m pipeline.ingest --skip-upload
        echo ""
    fi
fi

# ── Step 2: Run CPU pipeline ──
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🐢  Running CPU (pandas) pipeline …"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
CPU_START=$(date +%s%N)
python -m pipeline.cpu_etl $MODE
CPU_END=$(date +%s%N)
CPU_MS=$(( (CPU_END - CPU_START) / 1000000 ))
CPU_SECS=$(echo "scale=2; $CPU_MS / 1000" | bc)
echo ""

# ── Step 3: Run GPU pipeline ──
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀  Running GPU (cuDF) pipeline …"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
GPU_START=$(date +%s%N)
python -m pipeline.rapids_etl $MODE
GPU_END=$(date +%s%N)
GPU_MS=$(( (GPU_END - GPU_START) / 1000000 ))
GPU_SECS=$(echo "scale=2; $GPU_MS / 1000" | bc)
echo ""

# ── Step 4: Print results ──
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║               BENCHMARK RESULTS                          ║"
echo "╠═══════════════════════════════════════════════════════════╣"
printf "║  🐢 CPU (pandas):   %8s seconds                    ║\n" "$CPU_SECS"
printf "║  🚀 GPU (cuDF):     %8s seconds                    ║\n" "$GPU_SECS"

if [ "$GPU_MS" -gt 0 ]; then
    SPEEDUP=$(echo "scale=1; $CPU_MS / $GPU_MS" | bc)
    printf "║  ⚡ Speed-up:       %8sx                            ║\n" "$SPEEDUP"
fi

echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "✅  Benchmark complete!"
