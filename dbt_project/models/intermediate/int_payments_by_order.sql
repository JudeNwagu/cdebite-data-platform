select
    order_id,

    count(*) as payment_attempt_count,

    count_if(payment_status = 'succeeded')
        as successful_payment_count,

    count_if(payment_status = 'failed')
        as failed_payment_count,

    sum(
        case
            when payment_status = 'succeeded'
            then amount
            else 0
        end
    ) as successful_payment_amount,

    sum(
        case
            when payment_status = 'failed'
            then amount
            else 0
        end
    ) as failed_attempt_amount,

    count(distinct currency) as currency_count,

    min(currency) as currency,

    min(
        case
            when payment_status = 'succeeded'
            then created_at
        end
    ) as first_successful_payment_at

from {{ ref('stg_payments') }}

group by order_id
