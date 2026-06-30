"""Centralized configuration for SupplyPulse AI pipeline."""
import os
from pathlib import Path

# Load .env file if present
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass  # python-dotenv not installed; rely on exported env vars

# ─── Google Cloud ────────────────────────────────────────────
PROJECT_ID       = os.environ.get("GCP_PROJECT_ID", "project-5bb9f6e9-bc3c-41b7-9aa")
REGION           = os.environ.get("GCP_REGION", "asia-southeast1")
BUCKET_NAME      = os.environ.get("GCS_BUCKET", "supplypulse-raw-data")
BQ_DATASET       = os.environ.get("BQ_DATASET", "supplypulse")

# ─── BigQuery tables ────────────────────────────────────────
TABLE_SUPPLIERS            = f"{PROJECT_ID}.{BQ_DATASET}.suppliers"
TABLE_SHIPMENTS            = f"{PROJECT_ID}.{BQ_DATASET}.shipments"
TABLE_PORT_EVENTS          = f"{PROJECT_ID}.{BQ_DATASET}.port_events"
TABLE_WEATHER_ALERTS       = f"{PROJECT_ID}.{BQ_DATASET}.weather_alerts"
TABLE_NEWS_SIGNALS         = f"{PROJECT_ID}.{BQ_DATASET}.news_signals"
TABLE_SUPPLIER_RISK_SCORES = f"{PROJECT_ID}.{BQ_DATASET}.supplier_risk_scores"
TABLE_DAILY_BRIEFINGS      = f"{PROJECT_ID}.{BQ_DATASET}.daily_briefings"
TABLE_BENCHMARK            = f"{PROJECT_ID}.{BQ_DATASET}.benchmark_results"

# ─── Gemini ─────────────────────────────────────────────────
GEMINI_API_KEY   = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL     = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

# ─── Paths ──────────────────────────────────────────────────
ROOT_DIR         = Path(__file__).resolve().parent.parent
DATA_DIR         = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# ─── Synthetic data parameters ──────────────────────────────
SYNTHETIC_SHIPMENT_ROWS  = int(os.environ.get("SYNTHETIC_ROWS", "500000"))
SYNTHETIC_EVENT_ROWS     = int(os.environ.get("SYNTHETIC_EVENT_ROWS", "5000"))

# ─── APAC reference data ────────────────────────────────────
APAC_PORTS = [
    {"code": "SGSIN", "name": "Singapore",          "country": "Singapore",  "lat": 1.29,   "lon": 103.85},
    {"code": "CNSHA", "name": "Shanghai",            "country": "China",      "lat": 31.23,  "lon": 121.47},
    {"code": "CNSZX", "name": "Shenzhen",            "country": "China",      "lat": 22.54,  "lon": 114.06},
    {"code": "HKHKG", "name": "Hong Kong",           "country": "Hong Kong",  "lat": 22.32,  "lon": 114.17},
    {"code": "JPYOK", "name": "Yokohama",            "country": "Japan",      "lat": 35.44,  "lon": 139.64},
    {"code": "KRPUS", "name": "Busan",               "country": "South Korea","lat": 35.10,  "lon": 129.04},
    {"code": "MYPKG", "name": "Port Klang",          "country": "Malaysia",   "lat": 3.00,   "lon": 101.39},
    {"code": "THBKK", "name": "Laem Chabang",        "country": "Thailand",   "lat": 13.08,  "lon": 100.88},
    {"code": "VNHPH", "name": "Hai Phong",           "country": "Vietnam",    "lat": 20.86,  "lon": 106.68},
    {"code": "INMAA", "name": "Chennai",             "country": "India",      "lat": 13.08,  "lon": 80.27},
    {"code": "INNSA", "name": "Nhava Sheva (JNPT)",  "country": "India",      "lat": 18.95,  "lon": 72.95},
    {"code": "IDJKT", "name": "Tanjung Priok",       "country": "Indonesia",  "lat": -6.10,  "lon": 106.87},
    {"code": "TWKHH", "name": "Kaohsiung",           "country": "Taiwan",     "lat": 22.62,  "lon": 120.31},
    {"code": "PHMNL", "name": "Manila",              "country": "Philippines","lat": 14.60,  "lon": 120.97},
    {"code": "BDCGP", "name": "Chittagong",          "country": "Bangladesh", "lat": 22.33,  "lon": 91.83},
]

APAC_SUPPLIERS = [
    {
        "id": "SUP-0001", "name": "Shenzhen MicroTech", "country": "China", "city": "Shenzhen",
        "lat": 22.54, "lng": 114.06, "port_code": "CNSZX", "category": "Semiconductors",
        "tier": 1, "annual_spend_usd": 15000000.0, "contract_start": "2023-01-15", "contract_end": "2027-01-15"
    },
    {
        "id": "SUP-0002", "name": "TechVina Components", "country": "Vietnam", "city": "Hai Phong",
        "lat": 20.86, "lng": 106.68, "port_code": "VNHPH", "category": "PCB Assemblies",
        "tier": 1, "annual_spend_usd": 8500000.0, "contract_start": "2023-03-10", "contract_end": "2026-03-10"
    },
    {
        "id": "SUP-0003", "name": "PT Nusantara Elektro", "country": "Indonesia", "city": "Jakarta",
        "lat": -6.10, "lng": 106.87, "port_code": "IDJKT", "category": "Battery Cells",
        "tier": 2, "annual_spend_usd": 6200000.0, "contract_start": "2023-06-01", "contract_end": "2026-06-01"
    },
    {
        "id": "SUP-0004", "name": "Thai Precision Parts", "country": "Thailand", "city": "Chonburi",
        "lat": 13.08, "lng": 100.88, "port_code": "THBKK", "category": "Metal Stampings",
        "tier": 1, "annual_spend_usd": 4100000.0, "contract_start": "2023-02-20", "contract_end": "2026-02-20"
    },
    {
        "id": "SUP-0005", "name": "Mumbai Metals Ltd", "country": "India", "city": "Mumbai",
        "lat": 18.95, "lng": 72.95, "port_code": "INNSA", "category": "Raw Materials",
        "tier": 2, "annual_spend_usd": 3200000.0, "contract_start": "2024-01-10", "contract_end": "2027-01-10"
    },
    {
        "id": "SUP-0006", "name": "Seoul Semi Corp", "country": "South Korea", "city": "Busan",
        "lat": 35.10, "lng": 129.04, "port_code": "KRPUS", "category": "Semiconductors",
        "tier": 1, "annual_spend_usd": 12000000.0, "contract_start": "2023-05-15", "contract_end": "2026-05-15"
    },
    {
        "id": "SUP-0007", "name": "Taiwan ChipWorks", "country": "Taiwan", "city": "Kaohsiung",
        "lat": 22.62, "lng": 120.31, "port_code": "TWKHH", "category": "Semiconductors",
        "tier": 1, "annual_spend_usd": 22000000.0, "contract_start": "2023-01-01", "contract_end": "2028-01-01"
    },
    {
        "id": "SUP-0008", "name": "Manila Assemblies Inc", "country": "Philippines", "city": "Manila",
        "lat": 14.60, "lng": 120.97, "port_code": "PHMNL", "category": "Connectors",
        "tier": 2, "annual_spend_usd": 2800000.0, "contract_start": "2024-03-01", "contract_end": "2027-03-01"
    },
    {
        "id": "SUP-0009", "name": "Singapore LogiParts", "country": "Singapore", "city": "Singapore",
        "lat": 1.29, "lng": 103.85, "port_code": "SGSIN", "category": "Packaging",
        "tier": 1, "annual_spend_usd": 1800000.0, "contract_start": "2023-08-01", "contract_end": "2026-08-01"
    },
    {
        "id": "SUP-0010", "name": "Dhaka Textiles Co", "country": "Bangladesh", "city": "Chittagong",
        "lat": 22.33, "lng": 91.83, "port_code": "BDCGP", "category": "Packaging",
        "tier": 2, "annual_spend_usd": 950000.0, "contract_start": "2024-05-01", "contract_end": "2026-05-01"
    },
    {
        "id": "SUP-0011", "name": "SuZhou Electronics", "country": "China", "city": "Shanghai",
        "lat": 31.23, "lng": 121.47, "port_code": "CNSHA", "category": "Sensors",
        "tier": 1, "annual_spend_usd": 9800000.0, "contract_start": "2023-09-01", "contract_end": "2026-09-01"
    },
    {
        "id": "SUP-0012", "name": "Hanoi Industrial Grp", "country": "Vietnam", "city": "Hai Phong",
        "lat": 20.86, "lng": 106.68, "port_code": "VNHPH", "category": "Cable Harnesses",
        "tier": 1, "annual_spend_usd": 3700000.0, "contract_start": "2023-11-01", "contract_end": "2026-11-01"
    },
    {
        "id": "SUP-0013", "name": "Bandung Manufacturing", "country": "Indonesia", "city": "Jakarta",
        "lat": -6.10, "lng": 106.87, "port_code": "IDJKT", "category": "Plastic Moldings",
        "tier": 2, "annual_spend_usd": 1500000.0, "contract_start": "2024-02-15", "contract_end": "2027-02-15"
    },
    {
        "id": "SUP-0014", "name": "Chennai Castings Pvt", "country": "India", "city": "Chennai",
        "lat": 13.08, "lng": 80.27, "port_code": "INMAA", "category": "Metal Stampings",
        "tier": 1, "annual_spend_usd": 5400000.0, "contract_start": "2023-07-01", "contract_end": "2026-07-01"
    },
    {
        "id": "SUP-0015", "name": "Yokohama AutoParts", "country": "Japan", "city": "Yokohama",
        "lat": 35.44, "lng": 139.64, "port_code": "JPYOK", "category": "Motors & Actuators",
        "tier": 1, "annual_spend_usd": 11000000.0, "contract_start": "2023-04-01", "contract_end": "2027-04-01"
    },
    {
        "id": "SUP-0016", "name": "KL Rubber Industries", "country": "Malaysia", "city": "Klang",
        "lat": 3.00, "lng": 101.39, "port_code": "MYPKG", "category": "Chemicals",
        "tier": 2, "annual_spend_usd": 2400000.0, "contract_start": "2024-06-01", "contract_end": "2027-06-01"
    },
    {
        "id": "SUP-0017", "name": "HK Global Trading", "country": "Hong Kong", "city": "Hong Kong",
        "lat": 22.32, "lng": 114.17, "port_code": "HKHKG", "category": "Connectors",
        "tier": 1, "annual_spend_usd": 7500000.0, "contract_start": "2023-10-01", "contract_end": "2026-10-01"
    },
    {
        "id": "SUP-0018", "name": "Busan Marine Supply", "country": "South Korea", "city": "Busan",
        "lat": 35.10, "lng": 129.04, "port_code": "KRPUS", "category": "Power Supplies",
        "tier": 2, "annual_spend_usd": 1900000.0, "contract_start": "2024-01-20", "contract_end": "2027-01-20"
    },
    {
        "id": "SUP-0019", "name": "Kaohsiung Steel Mill", "country": "Taiwan", "city": "Kaohsiung",
        "lat": 22.62, "lng": 120.31, "port_code": "TWKHH", "category": "Raw Materials",
        "tier": 1, "annual_spend_usd": 13500000.0, "contract_start": "2023-12-01", "contract_end": "2026-12-01"
    },
    {
        "id": "SUP-0020", "name": "Laem Chabang Freight", "country": "Thailand", "city": "Chonburi",
        "lat": 13.08, "lng": 100.88, "port_code": "THBKK", "category": "Capacitors",
        "tier": 2, "annual_spend_usd": 1200000.0, "contract_start": "2024-04-15", "contract_end": "2027-04-15"
    }
]

PRODUCT_CATEGORIES = [
    "Semiconductors", "PCB Assemblies", "Battery Cells", "Display Panels",
    "Metal Stampings", "Plastic Moldings", "Cable Harnesses", "Connectors",
    "Motors & Actuators", "Sensors", "Power Supplies", "Capacitors",
    "Raw Materials", "Packaging", "Chemicals"
]

EVENT_TYPES = [
    "CONGESTION", "STRIKE", "CLOSURE", "WEATHER", "CUSTOMS_DELAY"
]

SHIPMENT_STATUSES = ["IN_TRANSIT", "DELIVERED", "DELAYED", "CANCELLED"]
