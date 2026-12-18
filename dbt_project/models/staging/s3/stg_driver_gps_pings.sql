with source_data as (

    select *
    from {{ source('raw', 'driver_gps_pings') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by ping_id
        order by received_at desc nulls last,
                 _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    ping_id,
    courier_id,
    order_id,
    ping_timestamp,
    received_at,
    latitude,
    longitude,
    speed_kmh,
    heading_deg,
    accuracy_m,
    lower(trim(courier_status)) as courier_status,
    battery_pct,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
