"""
Exporte les tables finales (marts) et les abonnés newsletter en Parquet
pour Power BI. Les décimaux sont convertis en nombres à virgule (double)
pour un import sans surprise.

Usage (depuis le dossier du projet, après dbt build) :
    .venv\\Scripts\\python.exe scripts\\export_powerbi.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "maison_lumen.duckdb"
OUT = ROOT / "exports"
OUT.mkdir(exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)


def select_list(schema: str, table: str) -> str:
    cols = con.execute(
        "select column_name, data_type from information_schema.columns "
        "where table_schema = ? and table_name = ? order by ordinal_position",
        [schema, table],
    ).fetchall()
    parts = []
    for name, dtype in cols:
        if dtype.upper().startswith("DECIMAL"):
            parts.append(f'cast("{name}" as double) as "{name}"')
        else:
            parts.append(f'"{name}"')
    return ", ".join(parts)


tables = [r[0] for r in con.execute(
    "select table_name from information_schema.tables where table_schema = 'marts' order by 1"
).fetchall()]

for t in tables:
    path = OUT / f"{t}.parquet"
    con.execute(f"copy (select {select_list('marts', t)} from marts.{t}) to '{path.as_posix()}' (format parquet)")
    n = con.execute(f"select count(*) from marts.{t}").fetchone()[0]
    print(f"{t:<28} {n:>6} lignes -> {path.name}")

# Abonnés newsletter, avec un indicateur « déjà client »
path = OUT / "newsletter_subscribers.parquet"
con.execute(f"""
    copy (
        select s.*, s.subscriber_email_hash in (select customer_key from marts.dim_customers) as is_customer
        from staging.stg_woocommerce__newsletter_subscribers as s
    ) to '{path.as_posix()}' (format parquet)
""")
print(f"{'newsletter_subscribers':<28} -> {path.name}")
print("EXPORT_OK")
