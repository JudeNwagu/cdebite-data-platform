select
    campaign_promo_id,
    campaign_name,
    promo_code,
    discount_type,
    discount_value,
    discount_rate,
    min_order_subtotal,
    start_date,
    end_date,
    target_city,
    datediff(day, start_date, end_date) + 1
        as campaign_duration_days
from {{ ref('stg_marketing') }}
