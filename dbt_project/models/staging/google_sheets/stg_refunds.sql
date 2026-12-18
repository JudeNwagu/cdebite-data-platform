with source_data as (

    {{ latest_sheet_snapshot('refunds') }}

)

select
    ticket_id,
    order_id as original_order_id,
    nullif(
        lower(ltrim(trim(order_id), '#')),
        ''
    ) as order_id,
    trim(reason) as reason,
    refund_amount::number(18, 2) as refund_amount,
    lower(trim(status)) as status,
    {{ sheets_serial_to_timestamp('created_at') }} as created_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from source_data
