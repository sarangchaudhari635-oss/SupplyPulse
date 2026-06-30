view: v_latest_risk_scores {
  sql_table_name: `supplypulse.v_latest_risk_scores` ;;

  dimension: supplier_id {
    type: string
    primary_key: yes
    sql: ${TABLE}.supplier_id ;;
  }

  dimension: supplier_name {
    type: string
    sql: ${TABLE}.supplier_name ;;
  }

  dimension: country {
    type: string
    sql: ${TABLE}.country ;;
  }

  dimension: city {
    type: string
    sql: ${TABLE}.city ;;
  }

  dimension: category {
    type: string
    sql: ${TABLE}.category ;;
  }

  dimension: tier {
    type: number
    sql: ${TABLE}.tier ;;
  }

  dimension: annual_spend_usd {
    type: number
    sql: ${TABLE}.annual_spend_usd ;;
  }

  dimension: total_risk_score {
    type: number
    sql: ${TABLE}.total_risk_score ;;
  }

  dimension: risk_tier {
    type: string
    sql: ${TABLE}.risk_tier ;;
    html:
      {% if value == 'CRITICAL' %}
        <span style="color: #ff4757; font-weight: bold;">{{ value }}</span>
      {% elsif value == 'HIGH' %}
        <span style="color: #ff6348; font-weight: bold;">{{ value }}</span>
      {% elsif value == 'MEDIUM' %}
        <span style="color: #ffa502;">{{ value }}</span>
      {% else %}
        <span style="color: #2ed573;">{{ value }}</span>
      {% endif %} ;;
  }

  dimension: risk_delta_24h {
    type: number
    sql: ${TABLE}.risk_delta_24h ;;
  }

  dimension: top_risk_factor {
    type: string
    sql: ${TABLE}.top_risk_factor ;;
  }

  dimension: recommendation {
    type: string
    sql: ${TABLE}.recommendation ;;
  }

  dimension_group: scored_at {
    type: time
    timeframes: [raw, time, date, hour]
    sql: ${TABLE}.scored_at ;;
  }

  measure: count {
    type: count
    drill_fields: [supplier_name, country, total_risk_score, risk_tier]
  }

  measure: average_risk {
    type: average
    sql: ${total_risk_score} ;;
    value_format: "0.0"
  }
}
