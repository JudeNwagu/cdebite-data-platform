with orders as (

    select *
    from {{ ref('stg_orders') }}

),

contracts as (

    select *
    from {{ ref('stg_commission_contracts') }}

)

select
    o.order_id,
    o.restaurant_id,
    c.contract_id,
    c.commission_pct,
    c.commission_rate,
    c.effective_from,
    c.effective_to

from orders o

left join contracts c
    on o.restaurant_id = c.restaurant_id
    and convert_timezone('UTC', o.placed_at)::date
        between c.effective_from and c.effective_to
