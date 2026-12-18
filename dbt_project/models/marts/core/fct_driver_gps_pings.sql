select
    ping_id,
    courier_id,
    order_id,

    convert_timezone('UTC', ping_timestamp)::date
        as ping_date,

    ping_timestamp,
    received_at,

    speed_kmh,
    heading_deg,
    accuracy_m,
    courier_status,
    battery_pct,

    datediff(
        second,
        ping_timestamp,
        received_at
    ) as telemetry_latency_seconds,

    _ingested_at,
    _batch_id

from {{ ref('stg_driver_gps_pings') }}
