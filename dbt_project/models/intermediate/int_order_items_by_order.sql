select
    order_id,

    count(*) as order_line_count,

    sum(quantity) as total_item_quantity,

    sum(line_total) as item_subtotal_amount,

    count(distinct item_name) as distinct_item_count,

    count(distinct item_category)
        as distinct_item_category_count

from {{ ref('stg_order_items') }}

group by order_id
