-- Clients avec leur segment RFM (récence, fréquence, montant).
-- Les segments sont définis par des règles simples, lisibles par la marque.
with customers as (

    select * from {{ ref('int_customers') }}

),

reference as (

    select max(order_date) as reference_date
    from {{ ref('int_orders__enriched') }}
    where is_valid_order

),

scored as (

    select
        c.*,
        date_diff('day', c.last_order_date, r.reference_date)  as recency_days,
        case when not c.is_b2b then
            ntile(5) over (partition by c.is_b2b order by c.net_revenue)
        end                                                     as monetary_score
    from customers as c
    cross join reference as r

)

select
    *,
    case
        when is_b2b                                         then 'Revendeur'
        when order_count >= 3 and recency_days <= 365       then 'Fidèles actifs'
        when order_count >= 3                               then 'Fidèles à réactiver'
        when order_count = 2 and recency_days <= 365        then 'Clients en développement'
        when order_count = 2                                then 'À réactiver'
        when recency_days <= 90                             then 'Nouveaux clients'
        when recency_days <= 365                            then 'Acheteurs uniques récents'
        else 'Acheteurs uniques anciens'
    end                                                     as rfm_segment,
    coalesce(monetary_score = 5, false)                     as is_top_20_pct_value

from scored
