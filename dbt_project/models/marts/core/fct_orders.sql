select
    order_id,
    user_id,
    restaurant_id,
    courier_id,
    campaign_promo_id,
    contract_id,

    order_date,
    to_char(order_date, 'YYYYMMDD')::integer as date_key,

    order_status,
    promo_code,

    subtotal_amount,
    delivery_fee,
    discount_amount,
    total_amount,

    order_line_count,
    total_item_quantity,
    item_subtotal_amount,

    payment_attempt_count,
    successful_payment_count,
    failed_payment_count,
    successful_payment_amount,
    failed_attempt_amount,
    currency,

    refund_ticket_count,
    approved_refund_count,
    pending_refund_count,
    approved_refund_amount,
    pending_refund_amount,
    payment_less_approved_refunds,

    commission_pct,
    commission_rate,

    placed_at,
    preparing_at,
    picked_up_at,
    delivered_at,
    cancelled_at,
    updated_at,

    minutes_to_preparing,
    minutes_preparing_to_pickup,
    minutes_pickup_to_delivery,
    total_delivery_minutes,

    is_delivered,
    is_cancelled,
    has_promotion,
    has_successful_payment,

    not is_delivered and not is_cancelled
        as is_incomplete,

    _ingested_at,
    _batch_id

from {{ ref('int_orders_enriched') }}
