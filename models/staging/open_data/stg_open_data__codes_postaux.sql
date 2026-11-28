{{ config(enabled = var('with_open_data', false)) }}

{#
  Les colonnes sont choisies par motif de nom, pour résister aux petites
  variations d'en-tête entre deux versions du fichier La Poste.
#}
with source as (

    select
        columns('(?i)insee')               as code_commune_insee,
        columns('(?i)^nom_de_la_commune$') as nom_commune,
        columns('(?i)^code_postal$')       as code_postal
    from {{ source('open_data', 'laposte_codes_postaux') }}

)

select distinct
    lpad(trim(code_commune_insee), 5, '0')          as code_commune_insee,
    -- Paris, Lyon et Marseille : le fichier donne l'arrondissement,
    -- Filosofi publie aussi la commune entière.
    case
        when code_commune_insee like '751%' then '75056'
        when code_commune_insee like '6938%' then '69123'
        when code_commune_insee like '132%' then '13055'
        else lpad(trim(code_commune_insee), 5, '0')
    end                                             as code_commune_parent,
    trim(nom_commune)                               as nom_commune,
    {{ city_key('nom_commune') }}                   as commune_key,
    lpad(trim(code_postal), 5, '0')                 as code_postal

from source
where code_commune_insee is not null
