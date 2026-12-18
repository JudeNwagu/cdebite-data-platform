with source_data as (

    select *
    from {{ source('raw', 'orders') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by order_id
        order by updated_at desc,
                 _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    order_id,
    user_id,
    restaurant_id,
    delivery_latitude,
    delivery_longitude,
    courier_id,
    nullif(upper(trim(promo_code)), '') as promo_code,
    lower(trim(order_status)) as order_status,
    subtotal_amount,
    delivery_fee,
    discount_amount,
    total_amount,
    placed_at,
    preparing_at,
    picked_up_at,
    delivered_at,
    cancelled_at,
    updated_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
