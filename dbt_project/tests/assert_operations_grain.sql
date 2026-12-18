select
    order_date,
    restaurant_city,
    count(*) as duplicate_count

from {{ ref('mart_operations_daily_city') }}

group by
    order_date,
    restaurant_city

having count(*) > 1
