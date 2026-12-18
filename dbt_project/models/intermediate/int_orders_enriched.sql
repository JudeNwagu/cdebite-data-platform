with orders as (

    select *
    from {{ ref('stg_orders') }}

),

payments as (

    select *
    from {{ ref('int_payments_by_order') }}

),

refunds as (

    select *
    from {{ ref('int_refunds_by_order') }}

),

items as (

    select *
    from {{ ref('int_order_items_by_order') }}

),

commissions as (

    select *
    from {{ ref('int_order_commissions') }}

),

campaigns as (

    select *
    from {{ ref('stg_marketing') }}

)

select
    o.order_id,
    o.user_id,
    o.restaurant_id,
    o.courier_id,

    o.order_status,
    o.promo_code,
    m.campaign_promo_id,

    o.subtotal_amount,
    o.delivery_fee,
    o.discount_amount,
    o.total_amount,

    coalesce(i.order_line_count, 0)
        as order_line_count,

    coalesce(i.total_item_quantity, 0)
        as total_item_quantity,

    coalesce(i.item_subtotal_amount, 0)
        as item_subtotal_amount,

    coalesce(p.payment_attempt_count, 0)
        as payment_attempt_count,

    coalesce(p.successful_payment_count, 0)
        as successful_payment_count,

    coalesce(p.failed_payment_count, 0)
        as failed_payment_count,

    coalesce(p.successful_payment_amount, 0)
        as successful_payment_amount,

    coalesce(p.failed_attempt_amount, 0)
        as failed_attempt_amount,

    p.currency,

    coalesce(r.refund_ticket_count, 0)
        as refund_ticket_count,

    coalesce(r.approved_refund_count, 0)
        as approved_refund_count,

    coalesce(r.pending_refund_count, 0)
        as pending_refund_count,

    coalesce(r.approved_refund_amount, 0)
        as approved_refund_amount,

    coalesce(r.pending_refund_amount, 0)
        as pending_refund_amount,

    coalesce(p.successful_payment_amount, 0)
        - coalesce(r.approved_refund_amount, 0)
        as payment_less_approved_refunds,

    c.contract_id,
    c.commission_pct,
    c.commission_rate,

    o.delivery_latitude,
    o.delivery_longitude,

    o.placed_at,
    o.preparing_at,
    o.picked_up_at,
    o.delivered_at,
    o.cancelled_at,
    o.updated_at,

    convert_timezone('UTC', o.placed_at)::date
        as order_date,

    datediff(second, o.placed_at, o.preparing_at)
        / 60.0 as minutes_to_preparing,

    datediff(second, o.preparing_at, o.picked_up_at)
        / 60.0 as minutes_preparing_to_pickup,

    datediff(second, o.picked_up_at, o.delivered_at)
        / 60.0 as minutes_pickup_to_delivery,

    datediff(second, o.placed_at, o.delivered_at)
        / 60.0 as total_delivery_minutes,

    o.order_status = 'delivered' as is_delivered,

    o.order_status = 'cancelled' as is_cancelled,

    o.promo_code is not null as has_promotion,

    coalesce(p.successful_payment_count, 0) > 0
        as has_successful_payment,

    o._ingested_at,
    o._batch_id

from orders o

left join payments p
    on o.order_id = p.order_id

left join refunds r
    on lower(trim(o.order_id)) = r.order_id

left join items i
    on o.order_id = i.order_id

left join commissions c
    on o.order_id = c.order_id

left join campaigns m
    on o.promo_code = m.promo_code
