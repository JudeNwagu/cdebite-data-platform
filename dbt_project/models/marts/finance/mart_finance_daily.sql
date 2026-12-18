with daily_orders as (

    select
        order_date as activity_date,

        count(*) as total_orders,

        count_if(is_delivered) as delivered_orders,

        count_if(is_cancelled) as cancelled_orders,

        count_if(is_incomplete) as incomplete_orders,

        sum(successful_payment_amount)
            as successful_payment_amount,

        sum(approved_refund_amount)
            as approved_refund_amount,

        sum(pending_refund_amount)
            as pending_refund_amount,

        sum(payment_less_approved_refunds)
            as payments_less_approved_refunds,

        sum(
            case when is_delivered
            then subtotal_amount else 0 end
        ) as delivered_food_subtotal,

        sum(
            case when is_delivered
            then total_amount else 0 end
        ) as delivered_order_value,

        sum(
            case when is_delivered
            then delivery_fee else 0 end
        ) as delivered_delivery_fees,

        sum(
            case when is_delivered
            then discount_amount else 0 end
        ) as delivered_discounts,

        sum(
            case when is_delivered
            then round(
                subtotal_amount * commission_rate, 2
            )
            else 0 end
        ) as estimated_gross_commission

    from {{ ref('fct_orders') }}

    group by order_date

),

daily_shifts as (

    select
        shift_date as activity_date,

        count(*) as courier_shifts,

        sum(shift_duration_hours)
            as courier_shift_hours,

        sum(estimated_base_shift_cost)
            as estimated_base_courier_cost

    from {{ ref('fct_courier_shifts') }}

    group by shift_date

),

combined as (

    select
        coalesce(o.activity_date, s.activity_date)
            as activity_date,

        coalesce(o.total_orders, 0)
            as total_orders,

        coalesce(o.delivered_orders, 0)
            as delivered_orders,

        coalesce(o.cancelled_orders, 0)
            as cancelled_orders,

        coalesce(o.incomplete_orders, 0)
            as incomplete_orders,

        coalesce(o.successful_payment_amount, 0)
            as successful_payment_amount,

        coalesce(o.approved_refund_amount, 0)
            as approved_refund_amount,

        coalesce(o.pending_refund_amount, 0)
            as pending_refund_amount,

        coalesce(o.payments_less_approved_refunds, 0)
            as payments_less_approved_refunds,

        coalesce(o.delivered_food_subtotal, 0)
            as delivered_food_subtotal,

        coalesce(o.delivered_order_value, 0)
            as delivered_order_value,

        coalesce(o.delivered_delivery_fees, 0)
            as delivered_delivery_fees,

        coalesce(o.delivered_discounts, 0)
            as delivered_discounts,

        coalesce(o.estimated_gross_commission, 0)
            as estimated_gross_commission,

        coalesce(s.courier_shifts, 0)
            as courier_shifts,

        coalesce(s.courier_shift_hours, 0)
            as courier_shift_hours,

        coalesce(s.estimated_base_courier_cost, 0)
            as estimated_base_courier_cost

    from daily_orders o

    full outer join daily_shifts s
        on o.activity_date = s.activity_date

)

select
    *,

    estimated_gross_commission
        + delivered_delivery_fees
        as estimated_gross_platform_revenue,

    estimated_gross_commission
        + delivered_delivery_fees
        - estimated_base_courier_cost
        as estimated_revenue_less_base_courier_cost,

    round(
        estimated_base_courier_cost
        / nullif(delivered_orders, 0),
        2
    ) as estimated_base_cost_per_delivered_order

from combined
