{#
  Clé de rapprochement des noms de villes entre l'export WooCommerce
  et la base officielle des codes postaux (qui écrit "ST GERMAIN EN LAYE").
  "Saint-Germain-en-Laye" et "ST GERMAIN EN LAYE" donnent la même clé.
#}
{% macro city_key(col) -%}
    regexp_replace(
        regexp_replace(
            regexp_replace(
                upper(strip_accents(trim({{ col }}))),
                '[-'']', ' ', 'g'),
            '\bSAINTE\b', 'STE', 'g'),
        '\bSAINT\b', 'ST', 'g')
{%- endmacro %}
