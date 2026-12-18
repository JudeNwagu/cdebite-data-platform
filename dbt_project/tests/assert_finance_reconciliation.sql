with expected_orders as (

    select
        count(*) as total_orders,
        sum(successful_payment_amount)
            as successful_payment_amount,
        sum(approved_refund_amount)
            as approved_refund_amount,
        sum(pending_refund_amount)
            as pending_refund_amount,
        sum(
            case when is_delivered
            then round(
                subtotal_amount * commission_rate, 2
            ) + delivery_fee
            else 0 end
        ) as estimated_gross_platform_revenue

    from {{ ref('fct_orders') }}

),

expected_shifts as (

    select
        sum(estimated_base_shift_cost)
            as estimated_base_courier_cost

    from {{ ref('fct_courier_shifts') }}

),

actual as (

    select
        sum(total_orders) as total_orders,
        sum(successful_payment_amount)
            as successful_payment_amount,
        sum(approved_refund_amount)
            as approved_refund_amount,
        sum(pending_refund_amount)
            as pending_refund_amount,
        sum(estimated_gross_platform_revenue)
            as estimated_gross_platform_revenue,
        sum(estimated_base_courier_cost)
            as estimated_base_courier_cost

    from {{ ref('mart_finance_daily') }}

)

select a.*

from actual a
cross join expected_orders o
cross join expected_shifts s

where
    a.total_orders is distinct from o.total_orders

    or a.successful_payment_amount
        is distinct from o.successful_payment_amount

    or a.approved_refund_amount
        is distinct from o.approved_refund_amount

    or a.pending_refund_amount
        is distinct from o.pending_refund_amount

    or a.estimated_gross_platform_revenue
        is distinct from o.estimated_gross_platform_revenue

    or a.estimated_base_courier_cost
        is distinct from s.estimated_base_courier_cost
