-- La somme des lignes d'une commande doit égaler son montant net (à 5 centimes près).
select o.order_id, o.net_merchandise_amount, sum(l.net_amount) as lines_net
from {{ ref('fct_orders') }} as o
inner join {{ ref('fct_order_lines') }} as l using (order_id)
group by o.order_id, o.net_merchandise_amount
having abs(o.net_merchandise_amount - sum(l.net_amount)) > 0.05
