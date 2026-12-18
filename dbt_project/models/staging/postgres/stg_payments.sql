with source_data as (

    select *
    from {{ source('raw', 'payments') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by payment_id
        order by updated_at desc,
                 _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    payment_id,
    order_id,
    lower(trim(payment_method)) as payment_method,
    lower(trim(payment_status)) as payment_status,
    amount,
    upper(trim(currency)) as currency,
    provider_txn_ref,
    attempt_number,
    created_at,
    updated_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
