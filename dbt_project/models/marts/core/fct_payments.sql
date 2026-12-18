select
    payment_id,
    order_id,

    convert_timezone('UTC', created_at)::date
        as payment_date,

    payment_method,
    payment_status,
    amount,
    currency,
    attempt_number,

    payment_status = 'succeeded'
        as is_successful,

    payment_status = 'failed'
        as is_failed,

    case
        when payment_status = 'succeeded'
        then amount
        else 0
    end as successful_payment_amount,

    created_at,
    updated_at,
    _ingested_at,
    _batch_id

from {{ ref('stg_payments') }}
