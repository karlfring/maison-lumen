select
    order_id,
    customer_key,
    ordered_at,
    order_date,
    order_status,
    is_valid_order,
    customer_order_number,
    is_first_order,
    is_b2b,
    is_guest_checkout,
    order_channel,
    attribution_utm_campaign                as utm_campaign,
    attribution_device_type                 as device_type,
    coupon_code,
    payment_method,
    billing_postcode,
    billing_city_raw                        as billing_city,
    billing_country,
    subtotal_amount,
    discount_amount,
    net_merchandise_amount,
    shipping_amount,
    total_amount,
    shipping_amount = 0
        and billing_country in ('FR', 'MC')
        and not is_b2b                      as has_free_shipping

from {{ ref('int_orders__enriched') }}
