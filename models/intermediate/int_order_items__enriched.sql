-- Lignes de commande enrichies du produit et du contexte de la commande.
select
    i.order_item_id,
    i.order_id,
    o.customer_key,
    o.order_date,
    o.is_valid_order,
    o.is_first_order,
    o.is_b2b,
    o.order_channel,
    i.product_id,
    p.product_name,
    p.category,
    p.subcategory,
    p.collection,
    i.quantity,
    i.unit_price,
    i.gross_amount,
    i.discount_amount,
    i.net_amount

from {{ ref('stg_woocommerce__order_items') }} as i
inner join {{ ref('int_orders__enriched') }} as o using (order_id)
left join {{ ref('stg_woocommerce__products') }} as p using (product_id)
