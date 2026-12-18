with source_data as (

    select *
    from {{ source('raw', 'app_events') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by event_id
        order by ingested_at desc nulls last,
                 _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    event_id,
    session_id,
    user_id,
    order_id,
    restaurant_id,
    lower(trim(event_name)) as event_name,
    event_timestamp,
    ingested_at as source_ingested_at,
    nullif(upper(trim(promo_code)), '') as promo_code,
    lower(trim(device_platform)) as device_platform,
    trim(app_version) as app_version,
    trim(city) as city,
    try_parse_json(event_properties) as event_properties,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
