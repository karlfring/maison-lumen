# Maison Lumen : où trouver de nouveaux clients ?

Projet de Decision Analytics sur une marque d'accessoires parisienne **fictive**.
La question business n'est pas « d'où viennent mes clients ? », mais :

> **Où une petite marque de foulards et d'accessoires haut de gamme peut-elle trouver de nouveaux clients, et par quel canal aller les chercher ?**

Les données de ventes sont **inventées** (générées par `scripts/generate_data.py`). Elles reprennent la structure d'un export WooCommerce, pour que le même pipeline puisse ensuite recevoir le vrai export d'une marque. Le croisement avec des données publiques réelles (revenus, commerces) est prévu dans une prochaine étape.

Étude de cas complète : [karlfring.github.io/portfolio/maison-lumen.html](https://karlfring.github.io/portfolio/maison-lumen.html)

## Le rapport Power BI

![Vue d'ensemble](docs/captures/1_vue_ensemble.jpg)
![Canaux d'acquisition](docs/captures/3_canaux.jpg)

Les quatre pages sont dans [`docs/captures`](docs/captures). Le thème et les mesures DAX sont dans [`powerbi/`](powerbi).

## Les 4 questions du projet

| # | Question | Données | Livrable |
|---|----------|---------|----------|
| 1 | **Qui sont mes meilleurs clients, et à qui ressemblent-ils ?** | Commandes, lignes, clients | Segmentation RFM, profil des clients à forte valeur (gamme de 1er achat, zone, canal) |
| 2 | **Où sont les zones à fort potentiel où la marque est encore peu présente ?** *(à venir)* | Codes postaux clients + revenus INSEE (Filosofi) par commune | Carte « potentiel vs pénétration » : clients pour 10 000 ménages, croisé avec le niveau de vie |
| 3 | **Quelles boutiques pourraient revendre la marque ?** *(à venir)* | Base Sirene (établissements, code NAF) dans les zones à potentiel | Liste priorisée de revendeurs potentiels (concept stores, boutiques de mode, bijouteries, hôtels) |
| 4 | **Quels prospects la marque a-t-elle déjà sous la main ?** | Abonnés newsletter, clients salons | Abonnés actifs qui n'ont jamais acheté, et performance des salons comme canal de recrutement |

Les questions 1 et 4 sont traitées dans le rapport Power BI actuel ; les questions 2 et 3 attendent les données publiques. L'analyse des canaux (Instagram, Google, newsletter, salons) sert de fil rouge : elle dit **comment** aller chercher chaque cible, et quels canaux recrutent des clients qui rachètent.

## Données

### Données fictives (`data/raw/`)

| Fichier | Grain | Contenu |
|---------|-------|---------|
| `wc_orders.csv` | 1 ligne par commande | Date, statut, client (0 = commande invité), e-mail haché, ville, code postal, pays, montants, code promo, moyen de paiement, attribution WooCommerce (`_wc_order_attribution_*`) |
| `wc_order_items.csv` | 1 ligne par produit commandé | Produit, SKU, quantité, montant avant et après remise |
| `wc_products.csv` | 1 ligne par produit | Catalogue au format d'export produits WooCommerce : catégorie, collection, prix, stock |
| `newsletter_subscribers.csv` | 1 ligne par abonné | Date d'inscription, formulaire (pop-up, pied de page, salon, jeu concours), statut, ouvertures sur 90 jours |

Période : janvier 2023 à octobre 2026, environ 6 500 commandes, 2 600 clients particuliers, une vingtaine de revendeurs et 5 300 abonnés newsletter.

Ce qui est simulé, pour que l'analyse ait quelque chose à trouver :
- une saisonnalité cadeaux (Saint-Valentin, fête des mères, Noël) et des collections qui se lancent au printemps et à l'automne
- des campagnes Instagram et des salons ou pop-up stores qui recrutent des clients au comportement différent
- un effet du seuil de livraison offerte à 200 € sur le panier
- des données d'attribution vides avant février 2024 (la fonctionnalité est arrivée avec WooCommerce 8.5)
- des commandes invité sans identifiant client, à rapprocher par e-mail haché
- quelques défauts réalistes à nettoyer : codes postaux dont le zéro initial a sauté, casse des villes, commandes de test

### Données publiques réelles (prochaine étape, à télécharger)

| Source | Usage |
|--------|-------|
| [Base officielle des codes postaux (La Poste, data.gouv.fr)](https://www.data.gouv.fr/) | Passer du code postal au code commune INSEE |
| [Filosofi, revenus et pauvreté des ménages par commune (INSEE)](https://www.insee.fr/fr/statistiques/8984752) | Niveau de vie médian, nombre de ménages fiscaux, pour estimer le potentiel par zone |
| [Base Sirene des établissements (INSEE, data.gouv.fr)](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret) | Commerces susceptibles de revendre la marque, filtrés par code NAF et commune |

Codes NAF envisagés pour les revendeurs : 47.71Z (habillement), 47.77Z (bijouterie), 47.78C (autres commerces spécialisés), 47.19B (magasins non spécialisés, dont concept stores), 55.10Z (hôtels). Attention : la base Sirene passe à la nomenclature NAF 2025 début janvier 2027, il faudra vérifier les nouveaux codes.

## Architecture

Stack 100 % locale et gratuite : **dbt Core + DuckDB**, sans serveur ni compte cloud. La base est un simple fichier `maison_lumen.duckdb`.

```
data/raw (CSV WooCommerce) + data/external (open data)
   -> staging       : typage, nettoyage, renommage            [fait]
   -> intermediate  : clients unifiés (compte + invité), 1re commande, canal d'acquisition   [fait]
   -> marts         : dim_customers (RFM), fct_orders, fct_order_lines, dim_products,
                      mart_acquisition_channels                                        [fait]
   -> Power BI      : 4 pages (vue d'ensemble, clients, canaux, géographie et prospects),
                      à partir des marts exportés en Parquet
```

### Couche staging

| Modèle | Ce qu'il fait |
|--------|---------------|
| `stg_woocommerce__orders` | Types, montants, statut, commande invité, client pro, code postal nettoyé (zéro initial remis), clé de ville normalisée, attribution renommée, commandes de test signalées |
| `stg_woocommerce__order_items` | Montants brut, net, remise et prix unitaire par ligne |
| `stg_woocommerce__products` | Gamme et sous-catégorie séparées, collection, prix |
| `stg_woocommerce__newsletter_subscribers` | Statut d'abonnement et engagement |
| `stg_open_data__codes_postaux` | Code postal vers code commune INSEE (désactivé tant que le fichier La Poste n'est pas téléchargé) |

### Couches intermediate et marts

| Modèle | Ce qu'il fait |
|--------|---------------|
| `int_orders__enriched` | Commandes hors tests, clé client unique (compte ou invité), rang de la commande du client, canal d'acquisition |
| `int_order_items__enriched` | Lignes de commande enrichies du produit et de la commande |
| `int_customers` | Une ligne par client : historique, canal d'acquisition, gamme du premier achat, valeur sur 12 mois |
| `dim_customers` | Clients et segment RFM, repère des 20 % de clients à plus forte valeur |
| `fct_orders` | Une ligne par commande (hors tests), valide ou non |
| `fct_order_lines` | Une ligne par produit commandé |
| `dim_products` | Catalogue produits |
| `mart_acquisition_channels` | Clients, taux de rachat, panier d'entrée et valeur à 12 mois par canal |

Au total, 12 modèles actifs et 57 tests dbt.

Tests de la couche staging : unicité et non-nullité des clés, valeurs autorisées (statuts, types de source), intégrité entre commandes, lignes et produits, codes postaux français à 5 chiffres, cohérence des totaux.

C'est la couche staging qui absorbe le format de l'export : le format exact d'un vrai export dépend de l'outil utilisé (rapports Analytics de WooCommerce ou extension d'export). C'est la seule partie à adapter pour brancher les données réelles d'une marque.

## Installation (Windows)

dbt-core 1.x fonctionne avec Python 3.10 à 3.14 (pas avec Python 3.15). Le plus simple : double-cliquer sur `install.bat`. Il utilise Python 3.13 (et l'installe via winget s'il manque), crée l'environnement `.venv`, installe dbt + DuckDB, lance `dbt build` et écrit le résultat dans `install_log.txt`.

Pour travailler ensuite, dans un terminal ouvert dans le dossier du projet :

```bash
.venv\Scripts\activate
dbt build
```

Installation manuelle :

```bash
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install "dbt-core>=1.9,<2" dbt-duckdb pandas numpy

python scripts\generate_data.py --seed 42 --out data/raw
dbt build
```

Pour alimenter Power BI, double-cliquer ensuite sur `export_powerbi.bat` : il exporte les marts en Parquet dans `exports/` (résultat dans `export_log.txt`). Le rapport `.pbix` n'est pas dans le dépôt ; le thème et les mesures DAX sont dans `powerbi/`.

Le fichier `profiles.yml` est à la racine du projet : dbt le trouve tout seul quand la commande est lancée depuis ce dossier. Le paramètre `--seed` rend le jeu de données reproductible.

### Activer les données publiques

1. Télécharger la base officielle des codes postaux sur data.gouv.fr (format CSV).
2. L'enregistrer sous `data/external/laposte_codes_postaux.csv`.
3. Lancer `dbt build --vars "{with_open_data: true}"`.

Les colonnes sont repérées par leur nom (`insee`, `code_postal`, `nom_de_la_commune`), pour tolérer les petites variations d'en-tête entre versions du fichier.

## Fin de mission : suppression des données

`scripts\purge_donnees.bat` supprime les exports bruts, les données publiques, la base DuckDB, les dossiers `target` et `logs` et les journaux, après confirmation (taper SUPPRIMER). Il écrit un rapport daté de ce qui a été supprimé. Le code (modèles, scripts) est conservé.

## Avertissement

Maison Lumen est une marque inventée. Les clients, commandes, produits, sites référents et revendeurs sont fictifs. Les adresses e-mail sont remplacées par des empreintes, comme dans un export anonymisé.
