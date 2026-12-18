select
    event_id,
    session_id,
    user_id,
    order_id,
    restaurant_id,

    convert_timezone('UTC', event_timestamp)::date
        as event_date,

    event_name,
    event_timestamp,
    source_ingested_at,
    promo_code,
    device_platform,
    app_version,
    city,

    datediff(
        second,
        event_timestamp,
        source_ingested_at
    ) as source_ingestion_latency_seconds,

    _ingested_at,
    _batch_id

from {{ ref('stg_app_events') }}
