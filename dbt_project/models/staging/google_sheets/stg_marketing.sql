with source_data as (

    {{ latest_sheet_snapshot('marketing') }}

)

select
    campaign_promo_id,
    trim(campaign_name) as campaign_name,
    nullif(upper(trim(promo_code)), '') as promo_code,
    lower(trim(discount_type)) as discount_type,
    discount_value::number(18, 2) as discount_value,
    case
        when lower(trim(discount_type)) = 'percentage'
        then (discount_value / 100)::number(9, 6)
    end as discount_rate,
    min_order_subtotal::number(18, 2) as min_order_subtotal,
    {{ sheets_serial_to_date('start_date') }} as start_date,
    {{ sheets_serial_to_date('end_date') }} as end_date,
    trim(target_city) as target_city,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from source_data
