-- Une ligne par client (compte ou invité), avec son historique d'achat,
-- son canal d'acquisition et la gamme qui l'a fait entrer.
with valid_orders as (

    select * from {{ ref('int_orders__enriched') }}
    where is_valid_order

),

first_orders as (

    select customer_key, order_id, order_date, order_channel, net_merchandise_amount
    from valid_orders
    where is_first_order

),

first_category as (

    -- gamme qui pèse le plus dans la première commande
    select customer_key, category as first_category
    from {{ ref('int_order_items__enriched') }}
    where is_first_order
    qualify row_number() over (
        partition by customer_key order by net_amount desc, order_item_id
    ) = 1

),

latest_address as (

    select customer_key, billing_postcode, billing_city_raw, billing_city_key, billing_country
    from valid_orders
    qualify row_number() over (partition by customer_key order by ordered_at desc) = 1

),

agg as (

    select
        customer_key,
        max(wc_customer_id)                          as wc_customer_id,
        bool_and(is_guest_checkout)                  as is_always_guest,
        bool_or(is_b2b)                              as is_b2b,
        max(billing_company)                         as company_name,
        min(order_date)                              as first_order_date,
        max(order_date)                              as last_order_date,
        count(*)                                     as order_count,
        sum(net_merchandise_amount)                  as net_revenue,
        avg(net_merchandise_amount)                  as avg_basket,
        count(distinct date_trunc('year', order_date)) as active_years
    from valid_orders
    group by customer_key

),

value_12m as (

    -- valeur générée dans les 12 mois suivant le premier achat
    select v.customer_key, sum(v.net_merchandise_amount) as revenue_12m
    from valid_orders as v
    inner join first_orders as f using (customer_key)
    where v.order_date < f.order_date + interval 365 day
    group by v.customer_key

),

city_names as (

    -- orthographe la plus fréquente de chaque ville (corrige "PARIS", "paris"...)
    select billing_city_key, mode(billing_city_raw) as billing_city
    from valid_orders
    group by billing_city_key

),

newsletter as (

    select subscriber_email_hash as customer_key, subscribed_date, is_active_subscriber
    from {{ ref('stg_woocommerce__newsletter_subscribers') }}

)

select
    agg.*,
    f.order_channel                                  as acquisition_channel,
    f.net_merchandise_amount                         as first_order_amount,
    fc.first_category,
    agg.order_count > 1                              as is_repeat_customer,
    v.revenue_12m,
    agg.first_order_date <= (select max(order_date) from valid_orders) - interval 365 day
                                                     as has_12m_history,
    a.billing_postcode,
    cn.billing_city,
    a.billing_city_key,
    a.billing_country,
    n.customer_key is not null                       as is_newsletter_subscriber,
    coalesce(n.is_active_subscriber, false)          as is_active_subscriber,
    n.subscribed_date

from agg
left join first_orders as f using (customer_key)
left join first_category as fc using (customer_key)
left join latest_address as a using (customer_key)
left join city_names as cn on a.billing_city_key = cn.billing_city_key
left join newsletter as n using (customer_key)
left join value_12m as v using (customer_key)
