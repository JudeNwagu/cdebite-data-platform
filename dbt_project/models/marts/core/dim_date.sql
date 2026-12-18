with business_dates as (

    select convert_timezone('UTC', placed_at)::date as business_date
    from {{ ref('stg_orders') }}

    union all

    select convert_timezone('UTC', delivered_at)::date
    from {{ ref('stg_orders') }}

    union all

    select convert_timezone('UTC', cancelled_at)::date
    from {{ ref('stg_orders') }}

    union all

    select convert_timezone('UTC', created_at)::date
    from {{ ref('stg_payments') }}

    union all

    select convert_timezone('UTC', created_at)::date
    from {{ ref('stg_order_items') }}

    union all

    select convert_timezone('UTC', signup_at)::date
    from {{ ref('stg_users') }}

    union all

    select convert_timezone('UTC', created_at)::date
    from {{ ref('stg_couriers') }}

    union all

    select created_at::date
    from {{ ref('stg_refunds') }}

    union all

    select shift_start_ts::date
    from {{ ref('stg_courier_shifts') }}

    union all

    select shift_end_ts::date
    from {{ ref('stg_courier_shifts') }}

    union all

    select convert_timezone('UTC', event_timestamp)::date
    from {{ ref('stg_app_events') }}

    union all

    select convert_timezone('UTC', ping_timestamp)::date
    from {{ ref('stg_driver_gps_pings') }}

    union all

    select start_date
    from {{ ref('stg_marketing') }}

    union all

    select end_date
    from {{ ref('stg_marketing') }}

),

date_bounds as (

    select
        min(business_date) as start_date,
        max(business_date) as end_date
    from business_dates

),

date_offsets as (

    select
        row_number() over (order by seq4()) - 1 as day_offset
    from table(generator(rowcount => 36525))

),

calendar as (

    select
        dateadd(day, o.day_offset, b.start_date)::date
            as date_day
    from date_offsets o
    cross join date_bounds b
    where o.day_offset <= datediff(
        day, b.start_date, b.end_date
    )

)

select
    date_day,
    to_char(date_day, 'YYYYMMDD')::integer as date_key,
    year(date_day) as calendar_year,
    quarter(date_day) as calendar_quarter,
    month(date_day) as calendar_month,
    monthname(date_day) as month_name,
    day(date_day) as day_of_month,
    weekiso(date_day) as iso_week,
    yearofweekiso(date_day) as iso_week_year,
    dayofweekiso(date_day) as iso_day_of_week,
    dayname(date_day) as day_name,
    dayofweekiso(date_day) in (6, 7) as is_weekend
from calendar
