select
    courier_id,
    city,
    vehicle_type,
    created_at,
    convert_timezone('UTC', created_at)::date as registration_date
from {{ ref('stg_couriers') }}
