with source_data as (

    {{ latest_sheet_snapshot('commission_contracts') }}

)

select
    contract_id,
    restaurant_id,
    trim(restaurant_name) as restaurant_name,
    commission_pct::number(7, 4) as commission_pct,
    (commission_pct / 100)::number(9, 6) as commission_rate,
    onboarding_fee::number(18, 2) as onboarding_fee,
    {{ sheets_serial_to_date('effective_from') }} as effective_from,
    {{ sheets_serial_to_date('effective_to') }} as effective_to,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from source_data
