select
    user_id,
    city,
    signup_at,
    convert_timezone('UTC', signup_at)::date as signup_date,
    account_status
from {{ ref('stg_users') }}
