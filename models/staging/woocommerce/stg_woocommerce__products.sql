with source as (

    select * from {{ source('woocommerce', 'wc_products') }}

)

select
    cast("ID" as integer)                                     as product_id,
    trim("SKU")                                               as sku,
    trim("Name")                                              as product_name,
    lower(trim("Type"))                                       as product_type,
    cast("Published" as integer) = 1                          as is_published,
    cast("Regular price" as decimal(10, 2))                   as regular_price,
    -- "Foulards > Grands carrés" -> gamme + sous-catégorie
    trim(split_part("Categories", '>', 1))                    as category,
    nullif(trim(split_part("Categories", '>', 2)), '')        as subcategory,
    nullif(trim("Attribute 1 value(s)"), '')                  as collection,
    cast("Stock" as integer)                                  as stock_quantity,
    cast("Date created" as date)                              as created_date

from source
