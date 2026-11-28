{#
  Nettoie un code postal.
  France et Monaco : retire les espaces et remet le zéro initial perdu
  (ex. 6000 -> 06000, fréquent après un passage par Excel).
  Autres pays : supprime les espaces en trop et passe en majuscules.
#}
{% macro clean_postcode(postcode_col, country_col) -%}
    case
        when {{ country_col }} in ('FR', 'MC')
            then lpad(replace(trim({{ postcode_col }}), ' ', ''), 5, '0')
        else upper(trim({{ postcode_col }}))
    end
{%- endmacro %}
