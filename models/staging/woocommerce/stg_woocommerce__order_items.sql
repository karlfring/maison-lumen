with source as (

    select * from {{ source('woocommerce', 'wc_order_items') }}

)

select
    cast(line_item_id as integer)                  as order_item_id,
    cast(order_id as integer)                      as order_id,
    cast(product_id as integer)                    as product_id,
    trim(sku)                                      as sku,
    trim(item_name)                                as item_name,
    cast(quantity as integer)                      as quantity,
    cast(item_subtotal as decimal(10, 2))          as gross_amount,
    cast(item_total as decimal(10, 2))             as net_amount,
    cast(item_subtotal as decimal(10, 2))
        - cast(item_total as decimal(10, 2))       as discount_amount,
    cast(item_subtotal as decimal(10, 2))
        / nullif(cast(quantity as integer), 0)     as unit_price

from source
