with source_data as (

    select *
    from {{ source('raw', 'couriers') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by courier_id
        order by _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    courier_id,
    trim(full_name) as full_name,
    phone_number,
    trim(city) as city,
    lower(trim(vehicle_type)) as vehicle_type,
    created_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
