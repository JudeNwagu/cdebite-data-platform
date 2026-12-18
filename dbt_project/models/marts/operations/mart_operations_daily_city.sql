with daily_operations as (

    select
        o.order_date,

        r.city as restaurant_city,

        count(*) as total_orders,

        count_if(o.is_delivered)
            as delivered_orders,

        count_if(o.is_cancelled)
            as cancelled_orders,

        count_if(o.is_incomplete)
            as incomplete_orders,

        count(distinct o.user_id)
            as distinct_customers,

        count(distinct o.restaurant_id)
            as participating_restaurants,

        count(distinct o.courier_id)
            as assigned_couriers,

        count_if(o.courier_id is null)
            as unassigned_orders,

        count(
            case when o.is_delivered
            then o.total_delivery_minutes end
        ) as measured_delivery_count,

        sum(
            case when o.is_delivered
            then o.total_delivery_minutes
            else 0 end
        ) as total_delivery_minutes,

        avg(
            case when o.is_delivered
            then o.minutes_to_preparing end
        ) as avg_minutes_to_preparing,

        avg(
            case when o.is_delivered
            then o.minutes_preparing_to_pickup end
        ) as avg_minutes_preparing_to_pickup,

        avg(
            case when o.is_delivered
            then o.minutes_pickup_to_delivery end
        ) as avg_minutes_pickup_to_delivery,

        percentile_cont(0.90) within group (
            order by
                case when o.is_delivered
                then o.total_delivery_minutes end
        ) as p90_delivery_minutes,

        count_if(
            o.is_delivered
            and o.total_delivery_minutes > 60
        ) as deliveries_over_60_minutes

    from {{ ref('fct_orders') }} o

    join {{ ref('dim_restaurants') }} r
        on o.restaurant_id = r.restaurant_id

    group by
        o.order_date,
        r.city

)

select
    *,

    round(
        100.0 * delivered_orders
        / nullif(total_orders, 0),
        2
    ) as completion_rate_pct,

    round(
        100.0 * cancelled_orders
        / nullif(total_orders, 0),
        2
    ) as cancellation_rate_pct,

    round(
        100.0 * incomplete_orders
        / nullif(total_orders, 0),
        2
    ) as incomplete_rate_pct,

    round(
        total_delivery_minutes
        / nullif(measured_delivery_count, 0),
        2
    ) as avg_delivery_minutes,

    round(
        100.0 * deliveries_over_60_minutes
        / nullif(measured_delivery_count, 0),
        2
    ) as deliveries_over_60_minutes_pct

from daily_operations
