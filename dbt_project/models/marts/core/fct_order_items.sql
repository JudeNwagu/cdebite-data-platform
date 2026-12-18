select
    i.order_item_id,
    i.order_id,
    o.restaurant_id,

    convert_timezone('UTC', i.created_at)::date
        as item_date,

    i.item_name,
    i.item_category,
    i.quantity,
    i.unit_price,
    i.line_total,
    i.created_at,

    i._ingested_at,
    i._batch_id

from {{ ref('stg_order_items') }} i

left join {{ ref('stg_orders') }} o
    on i.order_id = o.order_id
