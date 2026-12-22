
-- CDEBite Data Platform
-- Business analysis: October 2026
-- Purpose: Reproduce management reporting and business insights.
-- Execution environment: Snowflake Snowsight.
-- All analytical queries are read-only.

USE ROLE CDEBITE_ANALYST_ROLE;
USE SECONDARY ROLES NONE;
USE WAREHOUSE CDEBITE_WH;
USE DATABASE CDEBITE_DB;
USE SCHEMA MARTS;

-- ============================================================
-- 1. FINANCIAL PERFORMANCE
-- ============================================================
-- Revenue estimates are not audited accounting figures.
-- Customer payments must not be confused with platform revenue.
-- The estimated cost gap is not a complete profit calculation.

SELECT
    MIN(activity_date) AS period_start,
    MAX(activity_date) AS period_end,
    SUM(total_orders) AS total_orders,
    SUM(delivered_orders) AS delivered_orders,
    SUM(successful_payment_amount) AS successful_payments,
    SUM(approved_refund_amount) AS approved_refunds,
    SUM(pending_refund_amount) AS pending_refunds,
    SUM(payments_less_approved_refunds) AS payments_less_refunds,
    SUM(delivered_order_value) AS delivered_order_value,
    SUM(estimated_gross_commission) AS estimated_commission,
    SUM(delivered_delivery_fees) AS delivery_fees,
    SUM(estimated_gross_platform_revenue) AS estimated_platform_revenue,
    SUM(courier_shift_hours) AS courier_hours,
    SUM(estimated_base_courier_cost) AS estimated_courier_cost,
    SUM(estimated_revenue_less_base_courier_cost) AS estimated_cost_gap,
    ROUND(
        SUM(estimated_base_courier_cost)
        / NULLIF(SUM(delivered_orders), 0), 2
    ) AS courier_cost_per_delivery,
    ROUND(
        SUM(estimated_gross_platform_revenue)
        / NULLIF(SUM(delivered_orders), 0), 2
    ) AS platform_revenue_per_delivery,
    ROUND(
        100.0 * SUM(estimated_gross_platform_revenue)
        / NULLIF(SUM(estimated_base_courier_cost), 0), 2
    ) AS courier_cost_coverage_pct
FROM CDEBITE_DB.MARTS.MART_FINANCE_DAILY;

-- ============================================================
-- 2. OPERATIONAL PERFORMANCE BY CITY
-- ============================================================
-- Restaurant city is used as a geographical proxy.
-- Rates are calculated from aggregate counts.
-- The 60-minute threshold is an analytical benchmark,
-- not a confirmed company service-level agreement.

SELECT
    restaurant_city,
    SUM(total_orders) AS total_orders,
    SUM(COALESCE(delivered_orders, 0)) AS delivered_orders,
    SUM(COALESCE(cancelled_orders, 0)) AS cancelled_orders,
    SUM(COALESCE(incomplete_orders, 0)) AS incomplete_orders,
    ROUND(
        100.0 * SUM(COALESCE(delivered_orders, 0))
        / NULLIF(SUM(total_orders), 0), 2
    ) AS completion_rate_pct,
    ROUND(
        100.0 * SUM(COALESCE(cancelled_orders, 0))
        / NULLIF(SUM(total_orders), 0), 2
    ) AS cancellation_rate_pct,
    ROUND(
        100.0 * SUM(COALESCE(incomplete_orders, 0))
        / NULLIF(SUM(total_orders), 0), 2
    ) AS incomplete_rate_pct,
    ROUND(
        SUM(total_delivery_minutes)
        / NULLIF(SUM(measured_delivery_count), 0), 2
    ) AS avg_delivery_minutes,
    SUM(COALESCE(deliveries_over_60_minutes, 0))
        AS deliveries_over_60_minutes,
    ROUND(
        100.0 * SUM(COALESCE(deliveries_over_60_minutes, 0))
        / NULLIF(SUM(measured_delivery_count), 0), 2
    ) AS delayed_delivery_rate_pct
FROM CDEBITE_DB.MARTS.MART_OPERATIONS_DAILY_CITY
GROUP BY restaurant_city
ORDER BY total_orders DESC;

-- ============================================================
-- 3. MARKETING CAMPAIGN PERFORMANCE
-- ============================================================
-- Eligibility anomalies are potential control issues,
-- not confirmed violations.
-- Campaign utilisation does not establish causal marketing ROI.

SELECT
    campaign_name,
    promo_code,
    target_city,
    promoted_orders,
    delivered_orders,
    distinct_customers,
    completion_rate_pct,
    total_order_discounts,
    delivered_order_discounts,
    delivered_order_value,
    avg_delivered_order_value,
    avg_discount_per_delivered_order,
    outside_campaign_dates,
    below_minimum_subtotal,
    restaurant_city_mismatches,
    orders_with_potential_eligibility_anomaly,
    potential_eligibility_anomaly_rate_pct
FROM CDEBITE_DB.MARTS.MART_MARKETING_CAMPAIGN_PERFORMANCE
ORDER BY promoted_orders DESC;
