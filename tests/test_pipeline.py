"""
SupplyPulse AI — Unit Tests
=============================
Run:  cd SupplyPulse && python -m pytest tests/ -v
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# Add project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


# ═══════════════════════════════════════════════════════════════
# Config tests
# ═══════════════════════════════════════════════════════════════

class TestConfig:
    def test_config_imports(self):
        from config.config import (
            PROJECT_ID, BQ_DATASET, BUCKET_NAME,
            APAC_PORTS, APAC_SUPPLIERS, PRODUCT_CATEGORIES,
        )
        assert PROJECT_ID
        assert BQ_DATASET == "supplypulse"
        assert len(APAC_PORTS) >= 10
        assert len(APAC_SUPPLIERS) >= 10
        assert len(PRODUCT_CATEGORIES) >= 5

    def test_ports_have_required_fields(self):
        from config.config import APAC_PORTS
        for port in APAC_PORTS:
            assert "code" in port
            assert "name" in port
            assert "country" in port
            assert "lat" in port
            assert "lon" in port
            assert isinstance(port["lat"], (int, float))
            assert isinstance(port["lon"], (int, float))

    def test_suppliers_have_required_fields(self):
        from config.config import APAC_SUPPLIERS
        for supplier in APAC_SUPPLIERS:
            assert "id" in supplier
            assert "name" in supplier
            assert "country" in supplier
            assert supplier["id"].startswith("SUP-")


# ═══════════════════════════════════════════════════════════════
# Ingestion tests
# ═══════════════════════════════════════════════════════════════

class TestIngestion:
    def test_generate_suppliers(self):
        from pipeline.ingest import generate_suppliers_df
        df = generate_suppliers_df()
        assert len(df) >= 20
        assert "supplier_id" in df.columns
        assert "port_code" in df.columns
        assert "category" in df.columns

    def test_generate_shipments(self):
        from pipeline.ingest import generate_shipments
        df = generate_shipments(100, seed=42)
        assert len(df) == 100
        assert "shipment_id" in df.columns
        assert "supplier_id" in df.columns
        assert "delay_days" in df.columns
        assert "status" in df.columns

    def test_generate_port_events(self):
        from pipeline.ingest import generate_port_events
        df = generate_port_events(50, seed=99)
        assert len(df) == 50
        assert "event_id" in df.columns
        assert "event_type" in df.columns
        assert "severity" in df.columns

    def test_generate_weather_alerts(self):
        from pipeline.ingest import generate_weather_alerts
        df = generate_weather_alerts(10, seed=101)
        assert len(df) == 10
        assert "alert_id" in df.columns
        assert "affected_regions" in df.columns
        assert "severity_category" in df.columns

    def test_generate_news_signals(self):
        from pipeline.ingest import generate_news_signals
        df = generate_news_signals(10, seed=202)
        assert len(df) == 10
        assert "signal_id" in df.columns
        assert "sentiment_score" in df.columns
        assert "affected_suppliers" in df.columns


# ═══════════════════════════════════════════════════════════════
# Risk scoring tests
# ═══════════════════════════════════════════════════════════════

class TestRiskScorer:
    def _make_raw_dfs(self):
        suppliers = pd.DataFrame([
            {"supplier_id": "SUP-0001", "supplier_name": "TestCo", "country": "China", "port_code": "CNSZX", "tier": 1, "annual_spend_usd": 15000000.0},
            {"supplier_id": "SUP-0002", "supplier_name": "SafeCo", "country": "Japan", "port_code": "JPYOK", "tier": 2, "annual_spend_usd": 300000.0},
        ])
        shipments = pd.DataFrame([
            {"shipment_id": "SH-1", "supplier_id": "SUP-0001", "delay_days": 20.0, "status": "DELAYED"},
            {"shipment_id": "SH-2", "supplier_id": "SUP-0001", "delay_days": 15.0, "status": "DELAYED"},
            {"shipment_id": "SH-3", "supplier_id": "SUP-0002", "delay_days": 0.0, "status": "DELIVERED"},
        ])
        port_events = pd.DataFrame([
            {"event_id": "EV-1", "port_code": "CNSZX", "severity": 4},
        ])
        weather = pd.DataFrame([
            {"alert_id": "WE-1", "severity_category": 3, "affected_regions": ["CNSZX"]},
        ])
        news = pd.DataFrame([
            {"signal_id": "NE-1", "sentiment_score": -0.8, "risk_relevance": 0.9, "affected_suppliers": ["SUP-0001"]},
        ])
        return suppliers, shipments, port_events, weather, news

    def test_risk_score_calculation(self):
        from pipeline.rapids_etl import run_etl
        suppliers, shipments, port_events, weather, news = self._make_raw_dfs()
        result = run_etl(suppliers, shipments, port_events, weather, news)
        
        assert "total_risk_score" in result.columns
        assert "risk_tier" in result.columns
        
        testco = result[result["supplier_id"] == "SUP-0001"].iloc[0]
        safeco = result[result["supplier_id"] == "SUP-0002"].iloc[0]
        
        # TestCo is high risk because of delays, congestion, storm and negative news
        assert testco["total_risk_score"] > safeco["total_risk_score"]


# ═══════════════════════════════════════════════════════════════
# Briefing tests
# ═══════════════════════════════════════════════════════════════

class TestBriefing:
    def test_build_prompt(self):
        from agent.briefing import build_prompt
        risks = pd.DataFrame([
            {"supplier_id": "SUP-0001", "total_risk_score": 85.0, "risk_tier": "CRITICAL", "top_risk_factor": "WEATHER", "recommendation": "Monitor typhoon path"},
        ])
        prompt = build_prompt(risks)
        assert "SUP-0001" in prompt
        assert "85.0" in prompt
        assert "WEATHER" in prompt

    def test_fallback_briefing(self):
        from agent.briefing import _fallback_briefing
        text = _fallback_briefing("test prompt")
        assert "SUPPLYPULSE" in text
        assert len(text) > 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
