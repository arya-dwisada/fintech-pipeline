"""
Memuat CSV hasil generator ke tabel mentah (schema raw) di SQL Server.

Prasyarat:
  1. sql/01_create_raw_tables.sql sudah dijalankan di SSMS
  2. CSV sudah dibuat:  python -m data_generator.generate_data
  3. .env sudah benar dan etl/db.py tersedia

Jalankan dari akar repo:
    python -m etl.load_raw

Aman dijalankan ulang: tabel dikosongkan dulu, jadi hasilnya selalu sama
(tidak menggandakan data).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import text

DATA_DIR = Path(__file__).resolve().parent.parent / "data_generator" / "output"
CHUNK = 10_000

# tabel -> (kolom integer, kolom desimal)
TABLES = {
    "customers": (["customer_id"], []),
    "accounts": (["account_id", "customer_id"], []),
    "merchants": (["merchant_id"], []),
    "transactions": (["account_id", "merchant_id"], ["amount"]),
}


def read_csv(name: str) -> pd.DataFrame:
    # dtype=str: biarkan data apa adanya (mis. nol di depan nomor telepon)
    return pd.read_csv(DATA_DIR / f"{name}.csv", dtype=str,
                       keep_default_na=False, na_values=[""])


def prepare(df: pd.DataFrame, int_cols: list[str], dec_cols: list[str]) -> pd.DataFrame:
    """Ubah tipe kolom angka dan ganti NaN dengan None (menjadi NULL di SQL)."""
    df = df.copy()
    for c in int_cols:
        df[c] = pd.to_numeric(df[c], errors="raise").astype("Int64")
    for c in dec_cols:
        df[c] = pd.to_numeric(df[c], errors="raise").round(2)
    df = df.astype(object)
    return df.where(df.notna(), None)


def truncate(engine, table: str, schema: str | None) -> None:
    full = f"{schema}.{table}" if schema else table
    sql = f"TRUNCATE TABLE {full}" if engine.dialect.name == "mssql" else f"DELETE FROM {full}"
    with engine.begin() as conn:
        conn.execute(text(sql))


def load_table(engine, table: str, schema: str | None = "raw") -> int:
    int_cols, dec_cols = TABLES[table]
    df = prepare(read_csv(table), int_cols, dec_cols)
    truncate(engine, table, schema)
    df.to_sql(table, engine, schema=schema, if_exists="append",
              index=False, chunksize=CHUNK)
    return len(df)


def count_rows(engine, table: str, schema: str | None) -> int:
    full = f"{schema}.{table}" if schema else table
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT COUNT(*) FROM {full}")).scalar_one()


def main() -> None:
    from etl.db import get_engine

    engine = get_engine()
    for table in TABLES:
        n_csv = load_table(engine, table)
        n_db = count_rows(engine, table, "raw")
        status = "OK" if n_csv == n_db else "TIDAK COCOK"
        print(f"raw.{table:13s} CSV={n_csv:>9,d}  DB={n_db:>9,d}  [{status}]")


if __name__ == "__main__":
    main()
