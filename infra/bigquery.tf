resource "google_bigquery_dataset" "supplypulse" {
  dataset_id                  = var.bq_dataset
  friendly_name               = "SupplyPulse AI"
  description                 = "Supply chain risk intelligence dataset"
  location                    = "asia-southeast1"
  delete_contents_on_destroy  = true
}

# ── 1. SUPPLIERS ─────────────────────────────────────────────
resource "google_bigquery_table" "suppliers" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "suppliers"
  deletion_protection = false

  schema = jsonencode([
    { name = "supplier_id",       type = "STRING",    mode = "REQUIRED" },
    { name = "supplier_name",     type = "STRING",    mode = "REQUIRED" },
    { name = "country",           type = "STRING",    mode = "REQUIRED" },
    { name = "city",              type = "STRING",    mode = "NULLABLE" },
    { name = "lat",               type = "FLOAT64",   mode = "NULLABLE" },
    { name = "lng",               type = "FLOAT64",   mode = "NULLABLE" },
    { name = "port_code",         type = "STRING",    mode = "NULLABLE" },
    { name = "category",          type = "STRING",    mode = "NULLABLE" },
    { name = "tier",              type = "INT64",     mode = "NULLABLE" },
    { name = "annual_spend_usd",  type = "FLOAT64",   mode = "NULLABLE" },
    { name = "contract_start",    type = "DATE",      mode = "NULLABLE" },
    { name = "contract_end",      type = "DATE",      mode = "NULLABLE" },
    { name = "is_active",         type = "BOOLEAN",   mode = "NULLABLE" },
    { name = "inserted_at",       type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── 2. SHIPMENTS ─────────────────────────────────────────────
resource "google_bigquery_table" "shipments" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "shipments"
  deletion_protection = false

  schema = jsonencode([
    { name = "shipment_id",         type = "STRING",    mode = "REQUIRED" },
    { name = "supplier_id",         type = "STRING",    mode = "REQUIRED" },
    { name = "po_number",           type = "STRING",    mode = "NULLABLE" },
    { name = "origin_port",         type = "STRING",    mode = "NULLABLE" },
    { name = "destination_port",    type = "STRING",    mode = "NULLABLE" },
    { name = "vessel_imo",          type = "STRING",    mode = "NULLABLE" },
    { name = "container_id",        type = "STRING",    mode = "NULLABLE" },
    { name = "commodity_code",      type = "STRING",    mode = "NULLABLE" },
    { name = "quantity_units",      type = "FLOAT64",   mode = "NULLABLE" },
    { name = "weight_kg",           type = "FLOAT64",   mode = "NULLABLE" },
    { name = "value_usd",           type = "FLOAT64",   mode = "NULLABLE" },
    { name = "scheduled_etd",       type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "scheduled_eta",       type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "actual_etd",          type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "actual_eta",          type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "delay_days",          type = "FLOAT64",   mode = "NULLABLE" },
    { name = "status",              type = "STRING",    mode = "NULLABLE" },
    { name = "shipment_date",       type = "DATE",      mode = "NULLABLE" },
    { name = "inserted_at",         type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── 3. PORT_EVENTS ───────────────────────────────────────────
resource "google_bigquery_table" "port_events" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "port_events"
  deletion_protection = false

  schema = jsonencode([
    { name = "event_id",          type = "STRING",    mode = "REQUIRED" },
    { name = "port_code",         type = "STRING",    mode = "REQUIRED" },
    { name = "port_name",         type = "STRING",    mode = "NULLABLE" },
    { name = "country",           type = "STRING",    mode = "NULLABLE" },
    { name = "event_type",        type = "STRING",    mode = "NULLABLE" },
    { name = "severity",          type = "INT64",     mode = "NULLABLE" },
    { name = "start_ts",          type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "end_ts",            type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "avg_delay_hours",   type = "FLOAT64",   mode = "NULLABLE" },
    { name = "source_url",        type = "STRING",    mode = "NULLABLE" },
    { name = "description",       type = "STRING",    mode = "NULLABLE" },
    { name = "event_date",        type = "DATE",      mode = "NULLABLE" },
    { name = "inserted_at",       type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── 4. WEATHER_ALERTS ────────────────────────────────────────
resource "google_bigquery_table" "weather_alerts" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "weather_alerts"
  deletion_protection = false

  schema = jsonencode([
    { name = "alert_id",          type = "STRING",    mode = "REQUIRED" },
    { name = "event_name",        type = "STRING",    mode = "NULLABLE" },
    { name = "event_type",        type = "STRING",    mode = "NULLABLE" },
    { name = "severity_category", type = "INT64",     mode = "NULLABLE" },
    { name = "affected_regions",  type = "STRING",    mode = "REPEATED" }, # ARRAY<STRING> in BQ
    { name = "center_lat",        type = "FLOAT64",   mode = "NULLABLE" },
    { name = "center_lng",        type = "FLOAT64",   mode = "NULLABLE" },
    { name = "wind_speed_kmh",    type = "FLOAT64",   mode = "NULLABLE" },
    { name = "forecast_path",     type = "STRING",    mode = "NULLABLE" },
    { name = "valid_from",        type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "valid_to",          type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "source",            type = "STRING",    mode = "NULLABLE" },
    { name = "alert_date",        type = "DATE",      mode = "NULLABLE" },
    { name = "inserted_at",       type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── 5. NEWS_SIGNALS ──────────────────────────────────────────
resource "google_bigquery_table" "news_signals" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "news_signals"
  deletion_protection = false

  schema = jsonencode([
    { name = "signal_id",          type = "STRING",    mode = "REQUIRED" },
    { name = "headline",           type = "STRING",    mode = "NULLABLE" },
    { name = "source_name",        type = "STRING",    mode = "NULLABLE" },
    { name = "published_at",       type = "TIMESTAMP", mode = "NULLABLE" },
    { name = "url",                type = "STRING",    mode = "NULLABLE" },
    { name = "affected_countries", type = "STRING",    mode = "REPEATED" }, # ARRAY<STRING>
    { name = "affected_ports",     type = "STRING",    mode = "REPEATED" }, # ARRAY<STRING>
    { name = "affected_suppliers", type = "STRING",    mode = "REPEATED" }, # ARRAY<STRING>
    { name = "signal_type",        type = "STRING",    mode = "NULLABLE" },
    { name = "sentiment_score",    type = "FLOAT64",   mode = "NULLABLE" },
    { name = "risk_relevance",     type = "FLOAT64",   mode = "NULLABLE" },
    { name = "gemini_summary",     type = "STRING",    mode = "NULLABLE" },
    { name = "signal_date",        type = "DATE",      mode = "NULLABLE" },
    { name = "inserted_at",        type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── 6. SUPPLIER_RISK_SCORES ──────────────────────────────────
resource "google_bigquery_table" "supplier_risk_scores" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "supplier_risk_scores"
  deletion_protection = false

  schema = jsonencode([
    { name = "score_id",             type = "STRING",    mode = "REQUIRED" },
    { name = "supplier_id",          type = "STRING",    mode = "REQUIRED" },
    { name = "scored_at",            type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "delivery_risk_score",  type = "FLOAT64",   mode = "NULLABLE" },
    { name = "port_risk_score",      type = "FLOAT64",   mode = "NULLABLE" },
    { name = "weather_risk_score",   type = "FLOAT64",   mode = "NULLABLE" },
    { name = "news_risk_score",      type = "FLOAT64",   mode = "NULLABLE" },
    { name = "financial_risk_score", type = "FLOAT64",   mode = "NULLABLE" },
    { name = "total_risk_score",     type = "FLOAT64",   mode = "NULLABLE" },
    { name = "risk_tier",            type = "STRING",    mode = "NULLABLE" },
    { name = "risk_delta_24h",       type = "FLOAT64",   mode = "NULLABLE" },
    { name = "risk_delta_7d",        type = "FLOAT64",   mode = "NULLABLE" },
    { name = "top_risk_factor",      type = "STRING",    mode = "NULLABLE" },
    { name = "recommendation",       type = "STRING",    mode = "NULLABLE" },
    { name = "score_date",           type = "DATE",      mode = "NULLABLE" },
    { name = "inserted_at",          type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── 7. DAILY_BRIEFINGS ───────────────────────────────────────
resource "google_bigquery_table" "daily_briefings" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "daily_briefings"
  deletion_protection = false

  schema = jsonencode([
    { name = "briefing_id",     type = "STRING",    mode = "REQUIRED" },
    { name = "generated_at",    type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "user_id",         type = "STRING",    mode = "NULLABLE" },
    { name = "briefing_text",    type = "STRING",    mode = "NULLABLE" },
    { name = "critical_count",  type = "INT64",     mode = "NULLABLE" },
    { name = "high_count",      type = "INT64",     mode = "NULLABLE" },
    { name = "medium_count",    type = "INT64",     mode = "NULLABLE" },
    { name = "top_supplier_id", type = "STRING",    mode = "NULLABLE" },
    { name = "model_version",   type = "STRING",    mode = "NULLABLE" },
    { name = "briefing_date",   type = "DATE",      mode = "NULLABLE" },
    { name = "inserted_at",     type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}

# ── Benchmark results table (Internal comparison metric) ─────
resource "google_bigquery_table" "benchmark_results" {
  dataset_id = google_bigquery_dataset.supplypulse.dataset_id
  table_id   = "benchmark_results"
  deletion_protection = false

  schema = jsonencode([
    { name = "run_id",         type = "STRING",    mode = "REQUIRED" },
    { name = "engine",         type = "STRING",    mode = "NULLABLE" },
    { name = "rows_processed", type = "INT64",     mode = "NULLABLE" },
    { name = "runtime_secs",   type = "FLOAT64",   mode = "NULLABLE" },
    { name = "run_at",         type = "TIMESTAMP", mode = "NULLABLE" }
  ])
}
