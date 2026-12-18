select
    ticket_id,
    order_id,
    created_at::date as refund_date,
    reason,
    status,
    refund_amount,

    case
        when status = 'approved'
        then refund_amount
        else 0
    end as approved_refund_amount,

    case
        when status = 'pending'
        then refund_amount
        else 0
    end as pending_refund_amount,

    created_at,
    _ingested_at,
    _batch_id

from {{ ref('stg_refunds') }}
