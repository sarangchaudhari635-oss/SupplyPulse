# ── Looker Model Definition for SupplyPulse AI ───────────────

connection: "supplypulse_bq"

include: "/views/**/*.view"

explore: v_latest_risk_scores {
  label: "Latest Supplier Risk Scores"
  description: "Real-time risk scores refreshed every 4 hours"
}

explore: v_delivery_performance {
  label: "Delivery Performance (30 Days)"
  description: "Delivery performance summary statistics per supplier"
}

explore: v_active_disruptions {
  label: "Active Disruptions"
  description: "Ongoing port events and weather impacts affecting active suppliers"
}
