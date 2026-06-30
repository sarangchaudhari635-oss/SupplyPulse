- dashboard: supplypulse_risk
  title: "SupplyPulse AI — Risk Intelligence"
  layout: newspaper
  preferred_viewer: dashboards-next
  description: "Real-time APAC supply chain risk intelligence dashboard"

  filters:
    - name: risk_tier_filter
      title: "Risk Tier"
      type: field_filter
      explore: v_latest_risk_scores
      field: v_latest_risk_scores.risk_tier
      default_value: ""
      allow_multiple_values: true

    - name: country_filter
      title: "Country"
      type: field_filter
      explore: v_latest_risk_scores
      field: v_latest_risk_scores.country
      default_value: ""

  elements:
    # ── KPI Tiles ──
    - title: "Total Suppliers"
      type: single_value
      explore: v_latest_risk_scores
      measures: [v_latest_risk_scores.count]
      row: 0
      col: 0
      width: 6
      height: 4

    - title: "Average Risk Score"
      type: single_value
      explore: v_latest_risk_scores
      measures: [v_latest_risk_scores.average_risk]
      row: 0
      col: 6
      width: 6
      height: 4

    # ── Risk Heatmap ──
    - title: "APAC Risk Heatmap"
      type: looker_map
      explore: v_latest_risk_scores
      dimensions: [v_latest_risk_scores.country]
      measures: [v_latest_risk_scores.average_risk]
      row: 4
      col: 0
      width: 14
      height: 10

    # ── Top Alerts Table ──
    - title: "Top Supplier Alerts"
      type: looker_grid
      explore: v_latest_risk_scores
      dimensions: [v_latest_risk_scores.supplier_name, v_latest_risk_scores.country, v_latest_risk_scores.total_risk_score, v_latest_risk_scores.risk_tier, v_latest_risk_scores.recommendation]
      sorts: [v_latest_risk_scores.total_risk_score desc]
      limit: 10
      row: 4
      col: 14
      width: 10
      height: 10
