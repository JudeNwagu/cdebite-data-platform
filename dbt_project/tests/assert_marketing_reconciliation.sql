with expected as (

    select
        count(*) as promoted_orders,
        sum(discount_amount) as total_order_discounts

    from {{ ref('fct_orders') }}

    where campaign_promo_id is not null

),

actual as (

    select
        sum(promoted_orders) as promoted_orders,
        sum(total_order_discounts)
            as total_order_discounts

    from {{ ref('mart_marketing_campaign_performance') }}

)

select a.*

from actual a
cross join expected e

where
    a.promoted_orders
        is distinct from e.promoted_orders

    or a.total_order_discounts
        is distinct from e.total_order_discounts
