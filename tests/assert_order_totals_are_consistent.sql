-- Total = sous-total - remise + frais de port (à un centime près).
select order_id, subtotal_amount, discount_amount, shipping_amount, total_amount
from {{ ref('stg_woocommerce__orders') }}
where abs(subtotal_amount - discount_amount + shipping_amount - total_amount) > 0.01
