with expected as (

    select
        count(*) as total_orders,
        count_if(is_delivered) as delivered_orders,
        count_if(is_cancelled) as cancelled_orders,
        count_if(is_incomplete) as incomplete_orders

    from {{ ref('fct_orders') }}

),

actual as (

    select
        sum(total_orders) as total_orders,
        sum(delivered_orders) as delivered_orders,
        sum(cancelled_orders) as cancelled_orders,
        sum(incomplete_orders) as incomplete_orders

    from {{ ref('mart_operations_daily_city') }}

)

select a.*

from actual a
cross join expected e

where
    a.total_orders is distinct from e.total_orders

    or a.delivered_orders
        is distinct from e.delivered_orders

    or a.cancelled_orders
        is distinct from e.cancelled_orders

    or a.incomplete_orders
        is distinct from e.incomplete_orders
