with source_data as (

    select *
    from {{ source('raw', 'users') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by user_id
        order by updated_at desc,
                 _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    user_id,
    trim(full_name) as full_name,
    lower(trim(email)) as email,
    phone_number,
    trim(city) as city,
    signup_at,
    lower(trim(account_status)) as account_status,
    updated_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
