with source as (

    select * from {{ source('woocommerce', 'wc_orders') }}

),

renamed as (

    select
        -- identifiants
        cast(order_id as integer)                                   as order_id,
        cast(order_number as integer)                               as order_number,
        nullif(cast(customer_id as integer), 0)                     as wc_customer_id,
        billing_email_hash                                          as customer_email_hash,

        -- dates
        cast(order_date as timestamp)                               as ordered_at,
        cast(cast(order_date as timestamp) as date)                 as order_date,

        -- statut
        lower(trim(status))                                         as order_status,
        lower(trim(status)) = 'completed'                           as is_completed,

        -- client
        cast(customer_id as integer) = 0                            as is_guest_checkout,
        nullif(trim(billing_company), '')                           as billing_company,
        nullif(trim(billing_company), '') is not null               as is_b2b,

        -- géographie
        upper(trim(billing_country))                                as billing_country,
        upper(trim(shipping_country))                               as shipping_country,
        {{ clean_postcode('billing_postcode', 'upper(trim(billing_country))') }} as billing_postcode,
        trim(billing_city)                                          as billing_city_raw,
        {{ city_key('billing_city') }} as billing_city_key,

        -- montants (EUR, TTC)
        cast(order_subtotal as decimal(10, 2))                      as subtotal_amount,
        cast(cart_discount as decimal(10, 2))                       as discount_amount,
        cast(order_shipping as decimal(10, 2))                      as shipping_amount,
        cast(order_tax as decimal(10, 2))                           as tax_amount,
        cast(order_total as decimal(10, 2))                         as total_amount,
        cast(order_subtotal as decimal(10, 2))
            - cast(cart_discount as decimal(10, 2))                 as net_merchandise_amount,
        upper(trim(order_currency))                                 as currency,

        -- paiement et promotion
        lower(trim(payment_method))                                 as payment_method,
        nullif(upper(trim(coupon_code)), '')                        as coupon_code,

        -- attribution WooCommerce (vide avant WooCommerce 8.5)
        nullif(lower(trim(_wc_order_attribution_source_type)), '')  as attribution_source_type,
        nullif(lower(trim(_wc_order_attribution_utm_source)), '')   as attribution_utm_source,
        nullif(lower(trim(_wc_order_attribution_utm_medium)), '')   as attribution_utm_medium,
        nullif(lower(trim(_wc_order_attribution_utm_campaign)), '') as attribution_utm_campaign,
        nullif(trim(_wc_order_attribution_referrer), '')            as attribution_referrer,
        nullif(trim(_wc_order_attribution_device_type), '')         as attribution_device_type,
        cast(nullif(_wc_order_attribution_session_pages, '') as integer) as attribution_session_pages,
        cast(order_date as timestamp)
            >= cast('{{ var("attribution_start_date") }}' as timestamp) as has_attribution_tracking,

        -- contrôle qualité : commandes de test à exclure des analyses
        nullif(trim(customer_note), '')                             as customer_note,
        coalesce(customer_note ilike '%test%', false)
            or cast(order_total as decimal(10, 2)) <= 1             as is_test_order

    from source

)

select * from renamed
