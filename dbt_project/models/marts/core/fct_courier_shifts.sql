select
    shift_id,
    courier_id,
    city,
    vehicle_type,

    shift_start_ts::date as shift_date,
    shift_start_ts,
    shift_end_ts,
    shift_duration_hours,
    crosses_midnight,

    base_hourly_rate,
    peak_bonus_per_order,

    (
        shift_duration_hours * base_hourly_rate
    )::number(18, 2) as estimated_base_shift_cost,

    _ingested_at,
    _batch_id

from {{ ref('stg_courier_shifts') }}
