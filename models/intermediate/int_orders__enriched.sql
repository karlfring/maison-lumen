-- Commandes hors tests, rattachées à un client unique (compte ou invité)
-- via l'empreinte de l'e-mail, numérotées dans l'historique du client.
with orders as (

    select * from {{ ref('stg_woocommerce__orders') }}
    where not is_test_order

),

flagged as (

    select
        *,
        customer_email_hash                                  as customer_key,
        order_status in ('completed', 'processing')          as is_valid_order,
        {{ acquisition_channel('has_attribution_tracking', 'attribution_source_type',
                               'attribution_utm_source', 'attribution_utm_medium') }} as order_channel
    from orders

)

select
    *,
    case when is_valid_order then
        row_number() over (
            partition by customer_key, is_valid_order
            order by ordered_at, order_id
        )
    end                                                     as customer_order_number,
    case when is_valid_order then
        row_number() over (
            partition by customer_key, is_valid_order
            order by ordered_at, order_id
        ) = 1
    else false end                                          as is_first_order
from flagged
