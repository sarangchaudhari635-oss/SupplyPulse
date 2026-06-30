-- ═══════════════════════════════════════════════════════════════
-- SupplyPulse AI — BigQuery Schema & Views Initialization
-- ═══════════════════════════════════════════════════════════════

-- ── 1. SUPPLIERS ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.suppliers` (
  supplier_id       STRING    NOT NULL,
  supplier_name     STRING    NOT NULL,
  country           STRING    NOT NULL,
  city              STRING,
  lat               FLOAT64,
  lng               FLOAT64,
  port_code         STRING,
  category          STRING,
  tier              INT64,
  annual_spend_usd  FLOAT64,
  contract_start    DATE,
  contract_end      DATE,
  is_active         BOOL      DEFAULT TRUE,
  inserted_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY DATE(inserted_at)
CLUSTER BY country, category
OPTIONS (description = 'Master supplier registry');


-- ── 2. SHIPMENTS ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.shipments` (
  shipment_id         STRING    NOT NULL,
  supplier_id         STRING    NOT NULL,
  po_number           STRING,
  origin_port         STRING,
  destination_port    STRING,
  vessel_imo          STRING,
  container_id        STRING,
  commodity_code      STRING,
  quantity_units      FLOAT64,
  weight_kg           FLOAT64,
  value_usd           FLOAT64,
  scheduled_etd       TIMESTAMP,
  scheduled_eta       TIMESTAMP,
  actual_etd          TIMESTAMP,
  actual_eta          TIMESTAMP,
  delay_days          FLOAT64,
  status              STRING,
  shipment_date       DATE,
  inserted_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY shipment_date
CLUSTER BY supplier_id, status, origin_port
OPTIONS (description = 'Inbound shipment tracking — partitioned by day');


-- ── 3. PORT_EVENTS ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.port_events` (
  event_id          STRING    NOT NULL,
  port_code         STRING    NOT NULL,
  port_name         STRING,
  country           STRING,
  event_type        STRING,
  severity          INT64,
  start_ts          TIMESTAMP,
  end_ts            TIMESTAMP,
  avg_delay_hours   FLOAT64,
  source_url        STRING,
  description       STRING,
  event_date        DATE,
  inserted_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY event_date
CLUSTER BY port_code, event_type
OPTIONS (description = 'Port disruption events — congestion, strikes, weather');


-- ── 4. WEATHER_ALERTS ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.weather_alerts` (
  alert_id          STRING    NOT NULL,
  event_name        STRING,
  event_type        STRING,
  severity_category INT64,
  affected_regions  ARRAY<STRING>,
  center_lat        FLOAT64,
  center_lng        FLOAT64,
  wind_speed_kmh    FLOAT64,
  forecast_path     STRING,
  valid_from        TIMESTAMP,
  valid_to          TIMESTAMP,
  source            STRING,
  alert_date        DATE,
  inserted_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY alert_date
OPTIONS (description = 'Typhoon and severe weather alerts for APAC lanes');


-- ── 5. NEWS_SIGNALS ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.news_signals` (
  signal_id         STRING    NOT NULL,
  headline          STRING,
  source_name       STRING,
  published_at      TIMESTAMP,
  url               STRING,
  affected_countries ARRAY<STRING>,
  affected_ports    ARRAY<STRING>,
  affected_suppliers ARRAY<STRING>,
  signal_type       STRING,
  sentiment_score   FLOAT64,
  risk_relevance    FLOAT64,
  gemini_summary    STRING,
  signal_date       DATE,
  inserted_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY signal_date
CLUSTER BY signal_type
OPTIONS (description = 'Gemini-processed news signals affecting supply chain');


-- ── 6. SUPPLIER_RISK_SCORES ──────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.supplier_risk_scores` (
  score_id              STRING    NOT NULL,
  supplier_id           STRING    NOT NULL,
  scored_at             TIMESTAMP NOT NULL,
  delivery_risk_score   FLOAT64,
  port_risk_score       FLOAT64,
  weather_risk_score    FLOAT64,
  news_risk_score       FLOAT64,
  financial_risk_score  FLOAT64,
  total_risk_score      FLOAT64,
  risk_tier             STRING,
  risk_delta_24h        FLOAT64,
  risk_delta_7d         FLOAT64,
  top_risk_factor       STRING,
  recommendation        STRING,
  score_date            DATE,
  inserted_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY score_date
CLUSTER BY supplier_id, risk_tier
OPTIONS (description = 'Supplier risk scores — refreshed every 4 hours');


-- ── 7. DAILY_BRIEFINGS ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS `supplypulse.daily_briefings` (
  briefing_id       STRING    NOT NULL,
  generated_at      TIMESTAMP NOT NULL,
  user_id           STRING,
  briefing_text     STRING,
  critical_count    INT64,
  high_count        INT64,
  medium_count      INT64,
  top_supplier_id   STRING,
  model_version     STRING,
  briefing_date     DATE,
  inserted_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
PARTITION BY briefing_date
OPTIONS (description = 'Daily AI briefings generated per user');


-- ── VIEWS ────────────────────────────────────────────────────

-- Latest risk score per supplier (for dashboard)
CREATE OR REPLACE VIEW `supplypulse.v_latest_risk_scores` AS
SELECT
  s.supplier_id,
  s.supplier_name,
  s.country,
  s.city,
  s.category,
  s.tier,
  s.annual_spend_usd,
  r.total_risk_score,
  r.risk_tier,
  r.risk_delta_24h,
  r.top_risk_factor,
  r.recommendation,
  r.scored_at
FROM `supplypulse.suppliers` s
JOIN (
  SELECT *
  FROM `supplypulse.supplier_risk_scores`
  WHERE score_date = CURRENT_DATE()
  QUALIFY ROW_NUMBER() OVER (PARTITION BY supplier_id ORDER BY scored_at DESC) = 1
) r USING (supplier_id)
WHERE s.is_active = TRUE;


-- 30-day delivery performance per supplier
CREATE OR REPLACE VIEW `supplypulse.v_delivery_performance` AS
SELECT
  supplier_id,
  COUNT(*) AS total_shipments,
  COUNTIF(status = 'DELAYED') AS delayed_count,
  ROUND(COUNTIF(status = 'DELAYED') / COUNT(*) * 100, 1) AS delay_rate_pct,
  ROUND(AVG(delay_days), 1) AS avg_delay_days,
  ROUND(MAX(delay_days), 1) AS max_delay_days,
  ROUND(AVG(value_usd), 0) AS avg_shipment_value_usd
FROM `supplypulse.shipments`
WHERE shipment_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
  AND status IN ('DELIVERED', 'DELAYED')
GROUP BY supplier_id;


-- Active disruptions affecting our suppliers right now
CREATE OR REPLACE VIEW `supplypulse.v_active_disruptions` AS
SELECT
  pe.event_type,
  pe.port_name,
  pe.severity,
  pe.avg_delay_hours,
  pe.description,
  COUNT(DISTINCT s.supplier_id) AS affected_supplier_count,
  ARRAY_AGG(DISTINCT s.supplier_name LIMIT 5) AS sample_suppliers
FROM `supplypulse.port_events` pe
JOIN `supplypulse.suppliers` s ON s.port_code = pe.port_code
WHERE pe.end_ts IS NULL
   OR pe.end_ts > CURRENT_TIMESTAMP()
GROUP BY pe.event_type, pe.port_name, pe.severity, pe.avg_delay_hours, pe.description;
