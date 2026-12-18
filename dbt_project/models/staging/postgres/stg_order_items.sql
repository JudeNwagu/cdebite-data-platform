with source_data as (

    select *
    from {{ source('raw', 'order_items') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by order_item_id
        order by _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    order_item_id,
    order_id,
    trim(item_name) as item_name,
    trim(item_category) as item_category,
    quantity,
    unit_price,
    line_total,
    created_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
