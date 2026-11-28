-- Performance des canaux d'acquisition (clients particuliers).
-- La valeur à 12 mois ne compte que les clients arrivés depuis plus d'un an,
-- pour comparer des historiques de même durée.
select
    acquisition_channel,
    count(*)                                                        as customers,
    round(avg(case when is_repeat_customer then 1 else 0 end), 3)   as repeat_rate,
    round(avg(first_order_amount), 2)                               as avg_first_basket,
    round(avg(case when has_12m_history then revenue_12m end), 2)   as avg_value_12m,
    count(case when has_12m_history then 1 end)                     as customers_with_12m_history

from {{ ref('dim_customers') }}
where not is_b2b
group by acquisition_channel
