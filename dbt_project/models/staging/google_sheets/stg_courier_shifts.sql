with source_data as (

    {{ latest_sheet_snapshot('courier_shifts') }}

),

standardized as (

    select
        shift_id,
        courier_id,
        trim(city) as city,
        lower(trim(vehicle_type)) as vehicle_type,
        {{ sheets_serial_to_timestamp('shift_start_ts') }}
            as shift_start_ts,
        {{ sheets_serial_to_timestamp('shift_end_ts') }}
            as shift_end_ts,
        base_hourly_rate::number(18, 2) as base_hourly_rate,
        peak_bonus_per_order::number(18, 2) as peak_bonus_per_order,
        _ingested_at,
        _source_system,
        _source_entity,
        _batch_id,
        _source_file
    from source_data

)

select
    *,
    (
        datediff(second, shift_start_ts, shift_end_ts) / 3600.0
    )::number(12, 4) as shift_duration_hours,
    case
        when shift_end_ts::date > shift_start_ts::date
        then true
        else false
    end as crosses_midnight
from standardized
