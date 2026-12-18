select
    order_id,

    count(*) as refund_ticket_count,

    count_if(status = 'approved')
        as approved_refund_count,

    count_if(status = 'pending')
        as pending_refund_count,

    sum(
        case
            when status = 'approved'
            then refund_amount
            else 0
        end
    ) as approved_refund_amount,

    sum(
        case
            when status = 'pending'
            then refund_amount
            else 0
        end
    ) as pending_refund_amount,

    min(created_at) as first_refund_ticket_at,

    max(created_at) as latest_refund_ticket_at

from {{ ref('stg_refunds') }}

group by order_id
