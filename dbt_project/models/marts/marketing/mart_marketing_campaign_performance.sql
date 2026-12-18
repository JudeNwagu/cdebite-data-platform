with campaign_orders as (

    select
        o.campaign_promo_id,

        count(*) as promoted_orders,

        count_if(o.is_delivered)
            as delivered_orders,

        count_if(o.is_cancelled)
            as cancelled_orders,

        count_if(o.is_incomplete)
            as incomplete_orders,

        count(distinct o.user_id)
            as distinct_customers,

        sum(o.discount_amount)
            as total_order_discounts,

        sum(
            case when o.is_delivered
            then o.discount_amount else 0 end
        ) as delivered_order_discounts,

        sum(
            case when o.is_delivered
            then o.total_amount else 0 end
        ) as delivered_order_value,

        sum(o.successful_payment_amount)
            as successful_payment_amount,

        sum(o.approved_refund_amount)
            as approved_refund_amount,

        count_if(
            o.order_date not between
                m.start_date and m.end_date
        ) as outside_campaign_dates,

        count_if(
            o.subtotal_amount < m.min_order_subtotal
        ) as below_minimum_subtotal,

        count_if(
            upper(m.target_city) <> 'ALL'
            and upper(r.city) <> upper(m.target_city)
        ) as restaurant_city_mismatches,

        count_if(
            o.order_date not between
                m.start_date and m.end_date
            or o.subtotal_amount < m.min_order_subtotal
            or (
                upper(m.target_city) <> 'ALL'
                and upper(r.city) <> upper(m.target_city)
            )
        ) as orders_with_potential_eligibility_anomaly

    from {{ ref('fct_orders') }} o

    join {{ ref('dim_campaigns') }} m
        on o.campaign_promo_id = m.campaign_promo_id

    join {{ ref('dim_restaurants') }} r
        on o.restaurant_id = r.restaurant_id

    group by o.campaign_promo_id

),

combined as (

    select
        m.campaign_promo_id,
        m.campaign_name,
        m.promo_code,
        m.discount_type,
        m.discount_value,
        m.min_order_subtotal,
        m.target_city,
        m.start_date,
        m.end_date,

        coalesce(o.promoted_orders, 0)
            as promoted_orders,

        coalesce(o.delivered_orders, 0)
            as delivered_orders,

        coalesce(o.cancelled_orders, 0)
            as cancelled_orders,

        coalesce(o.incomplete_orders, 0)
            as incomplete_orders,

        coalesce(o.distinct_customers, 0)
            as distinct_customers,

        coalesce(o.total_order_discounts, 0)
            as total_order_discounts,

        coalesce(o.delivered_order_discounts, 0)
            as delivered_order_discounts,

        coalesce(o.delivered_order_value, 0)
            as delivered_order_value,

        coalesce(o.successful_payment_amount, 0)
            as successful_payment_amount,

        coalesce(o.approved_refund_amount, 0)
            as approved_refund_amount,

        coalesce(o.outside_campaign_dates, 0)
            as outside_campaign_dates,

        coalesce(o.below_minimum_subtotal, 0)
            as below_minimum_subtotal,

        coalesce(o.restaurant_city_mismatches, 0)
            as restaurant_city_mismatches,

        coalesce(
            o.orders_with_potential_eligibility_anomaly,
            0
        ) as orders_with_potential_eligibility_anomaly

    from {{ ref('dim_campaigns') }} m

    left join campaign_orders o
        on m.campaign_promo_id = o.campaign_promo_id

)

select
    *,

    round(
        100.0 * delivered_orders
        / nullif(promoted_orders, 0),
        2
    ) as completion_rate_pct,

    round(
        delivered_order_value
        / nullif(delivered_orders, 0),
        2
    ) as avg_delivered_order_value,

    round(
        delivered_order_discounts
        / nullif(delivered_orders, 0),
        2
    ) as avg_discount_per_delivered_order,

    round(
        100.0 * orders_with_potential_eligibility_anomaly
        / nullif(promoted_orders, 0),
        2
    ) as potential_eligibility_anomaly_rate_pct

from combined
