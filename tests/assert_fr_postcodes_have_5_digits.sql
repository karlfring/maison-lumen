-- Après nettoyage, tout code postal français ou monégasque doit faire 5 chiffres.
select order_id, billing_postcode
from {{ ref('stg_woocommerce__orders') }}
where billing_country in ('FR', 'MC')
  and not regexp_full_match(billing_postcode, '[0-9]{5}')
