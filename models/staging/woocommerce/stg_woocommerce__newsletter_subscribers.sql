with source as (

    select * from {{ source('woocommerce', 'newsletter_subscribers') }}

)

select
    email_hash                                   as subscriber_email_hash,
    cast(subscribed_at as date)                  as subscribed_date,
    lower(trim(signup_form))                     as signup_form,
    lower(trim(status))                          as subscription_status,
    lower(trim(status)) = 'subscribed'           as is_active_subscriber,
    cast(opens_last_90d as integer)              as opens_last_90d

from source
