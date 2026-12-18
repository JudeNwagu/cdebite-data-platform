with source_data as (

    select *
    from {{ source('raw', 'restaurants') }}

),

deduplicated as (

    select *
    from source_data
    qualify row_number() over (
        partition by restaurant_id
        order by updated_at desc,
                 _ingested_at desc,
                 _batch_id desc
    ) = 1

)

select
    restaurant_id,
    trim(restaurant_name) as restaurant_name,
    trim(cuisine_type) as cuisine_type,
    trim(city) as city,
    trim(street_address) as street_address,
    latitude,
    longitude,
    avg_prep_time_mins,
    is_active,
    created_at,
    updated_at,
    _ingested_at,
    _source_system,
    _source_entity,
    _batch_id,
    _source_file
from deduplicated
