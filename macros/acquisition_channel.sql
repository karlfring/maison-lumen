{#
  Regroupe les métadonnées d'attribution WooCommerce en canaux lisibles
  par la marque. Les commandes passées avant la mise en place du suivi
  sont classées à part, au lieu d'être confondues avec l'accès direct.
#}
{% macro acquisition_channel(tracked, source_type, utm_source, utm_medium) -%}
    case
        when not {{ tracked }} then 'Non suivi (avant fév. 2024)'
        when {{ source_type }} = 'admin' then 'Salon / vente directe'
        when {{ source_type }} = 'typein' then 'Accès direct'
        when {{ source_type }} = 'organic' then 'Recherche Google'
        when {{ source_type }} = 'utm' and {{ utm_medium }} = 'email' then 'Newsletter'
        when {{ source_type }} = 'utm' and {{ utm_source }} like '%instagram%' then 'Instagram (campagne)'
        when {{ source_type }} = 'referral' and {{ utm_source }} like '%instagram%' then 'Instagram (lien)'
        when {{ source_type }} = 'referral' and {{ utm_source }} like '%pinterest%' then 'Pinterest'
        when {{ source_type }} = 'referral' then 'Sites référents (blogs, presse)'
        when {{ source_type }} = 'utm' then 'Autre campagne'
        else 'Inconnu'
    end
{%- endmacro %}
