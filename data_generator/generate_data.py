"""
Generator data sintetis untuk proyek fintech-pipeline.

Membuat 4 file CSV (customers, accounts, merchants, transactions) di
data_generator/output/. Semua data fiktif. Email memakai domain example.com.

Data sengaja dibuat KOTOR supaya ada yang dibersihkan di ETL:
  - baris duplikat
  - nilai kosong (null)
  - format tanggal tidak konsisten
  - nominal negatif
  - penulisan status yang tidak seragam

Jalankan dari akar repo:
    python -m data_generator.generate_data
    python -m data_generator.generate_data --customers 2000 --transactions 50000
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

OUTPUT_DIR = Path(__file__).parent / "output"

TX_START = pd.Timestamp("2025-01-01")
TX_END = pd.Timestamp("2026-11-30")
REG_START = pd.Timestamp("2024-01-01")
REG_END = pd.Timestamp("2026-10-31")

CITIES = ["Jakarta", "Surabaya", "Bandung", "Medan", "Semarang", "Makassar",
          "Denpasar", "Yogyakarta", "Palembang", "Balikpapan"]
CITY_WEIGHTS = [0.30, 0.14, 0.12, 0.09, 0.07, 0.06, 0.06, 0.06, 0.05, 0.05]

MERCHANT_CATEGORIES = ["makanan_minuman", "belanja_online", "transportasi",
                       "tagihan_utilitas", "hiburan", "kesehatan",
                       "pendidikan", "pulsa_data", "travel"]

PAYMENT_METHODS = ["QRIS", "e_wallet", "virtual_account", "debit_card",
                   "credit_card", "bank_transfer"]
PAYMENT_WEIGHTS = [0.35, 0.25, 0.15, 0.12, 0.08, 0.05]

CHANNELS = ["mobile_app", "web", "pos"]
CHANNEL_WEIGHTS = [0.60, 0.25, 0.15]

# Probabilitas data kotor (bisa diubah untuk eksperimen)
DIRTY = {
    "cust_email_null": 0.03,
    "cust_city_null": 0.02,
    "cust_phone_format": 0.10,
    "cust_name_messy": 0.02,
    "cust_duplicate": 0.01,
    "merchant_city_null": 0.05,
    "merchant_category_messy": 0.03,
    "tx_date_format": 0.03,
    "tx_negative_amount": 0.005,
    "tx_amount_null": 0.003,
    "tx_status_variant": 0.05,
    "tx_payment_null": 0.01,
    "tx_merchant_null": 0.005,
    "tx_duplicate": 0.01,
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def pick(rng: np.random.Generator, n: int, p: float) -> np.ndarray:
    """Mask boolean: True dengan peluang p."""
    return rng.random(n) < p


def make_customers(n: int, rng: np.random.Generator, fake: Faker) -> pd.DataFrame:
    ids = np.arange(1, n + 1)
    names = [fake.name() for _ in range(n)]
    reg_days = rng.integers(0, (REG_END - REG_START).days + 1, n)
    reg_dates = REG_START + pd.to_timedelta(reg_days, unit="D")
    phones = ["08" + str(x) for x in rng.integers(10**9, 10**10, n)]
    df = pd.DataFrame({
        "customer_id": ids,
        "full_name": names,
        "email": [f"{slug(nm)}{i}@example.com" for nm, i in zip(names, ids)],
        "phone": phones,
        "city": rng.choice(CITIES, n, p=CITY_WEIGHTS),
        "registration_date": reg_dates.strftime("%Y-%m-%d"),
        "kyc_status": rng.choice(["verified", "pending", "rejected"], n,
                                 p=[0.70, 0.20, 0.10]),
    })
    return df


def make_accounts(customers: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    n = len(customers)
    second = pick(rng, n, 0.20)
    cust_ids = np.concatenate([customers["customer_id"].to_numpy(),
                               customers["customer_id"].to_numpy()[second]])
    reg = pd.to_datetime(
        pd.concat([customers["registration_date"],
                   customers["registration_date"][second]]).to_numpy())
    opened = reg + pd.to_timedelta(rng.integers(0, 31, len(cust_ids)), unit="D")
    opened = opened.where(opened < TX_END, TX_END - pd.Timedelta(days=1))
    df = pd.DataFrame({
        "account_id": np.arange(1, len(cust_ids) + 1),
        "customer_id": cust_ids,
        "account_type": rng.choice(["savings", "wallet", "credit"], len(cust_ids),
                                   p=[0.45, 0.45, 0.10]),
        "opened_date": opened.strftime("%Y-%m-%d"),
        "status": rng.choice(["active", "dormant", "closed"], len(cust_ids),
                             p=[0.85, 0.10, 0.05]),
    })
    return df


def make_merchants(n: int, rng: np.random.Generator, fake: Faker) -> pd.DataFrame:
    return pd.DataFrame({
        "merchant_id": np.arange(1, n + 1),
        "merchant_name": [fake.company() for _ in range(n)],
        "category": rng.choice(MERCHANT_CATEGORIES, n),
        "city": rng.choice(CITIES, n, p=CITY_WEIGHTS),
    })


def make_transactions(accounts: pd.DataFrame, customers: pd.DataFrame,
                      n_merchants: int, n_tx: int,
                      rng: np.random.Generator) -> pd.DataFrame:
    # Bobot aktivitas per akun: nasabah yang belum lolos verifikasi jarang
    # bertransaksi, akun ditutup / dormant hampir tidak aktif.
    kyc = accounts.merge(customers[["customer_id", "kyc_status"]],
                         on="customer_id", how="left")["kyc_status"]
    w = kyc.map({"verified": 1.0, "pending": 0.10, "rejected": 0.0}).to_numpy()
    w = w * accounts["status"].map({"active": 1.0, "dormant": 0.20,
                                    "closed": 0.05}).to_numpy()
    w = w / w.sum()
    acc_idx = rng.choice(len(accounts), n_tx, p=w)

    # Tanggal transaksi: setelah akun dibuka, sebelum TX_END
    total_days = (TX_END - TX_START).days
    opened = pd.to_datetime(accounts["opened_date"]).to_numpy()
    start_off = np.clip(((opened - np.datetime64(TX_START)) /
                         np.timedelta64(1, "D")).astype(int), 0, total_days - 1)
    so = start_off[acc_idx]
    span = total_days - so
    day_off = so + np.floor(rng.random(n_tx) * span).astype(int)

    hour_w = np.array([1, 1, 1, 1, 1, 2, 3, 5, 6, 6, 6, 7,
                       9, 8, 6, 6, 6, 7, 9, 10, 10, 8, 5, 2], dtype=float)
    hours = rng.choice(24, n_tx, p=hour_w / hour_w.sum())
    ts = (TX_START + pd.to_timedelta(day_off, unit="D")
          + pd.to_timedelta(hours, unit="h")
          + pd.to_timedelta(rng.integers(0, 60, n_tx), unit="m")
          + pd.to_timedelta(rng.integers(0, 60, n_tx), unit="s"))

    merch_w = 1.0 / np.arange(1, n_merchants + 1) ** 0.8
    merch_w = rng.permutation(merch_w)
    merchant_ids = rng.choice(np.arange(1, n_merchants + 1), n_tx,
                              p=merch_w / merch_w.sum())

    method = rng.choice(PAYMENT_METHODS, n_tx, p=PAYMENT_WEIGHTS)
    channel = rng.choice(CHANNELS, n_tx, p=CHANNEL_WEIGHTS)

    amount = np.exp(rng.normal(11.0, 1.1, n_tx))
    amount = np.where(method == "bank_transfer", amount * 3, amount)
    amount = np.clip(np.round(amount / 100) * 100, 1000, 50_000_000)

    # Status. Ada pola tersembunyi di sini untuk ditemukan lewat analisis
    # di minggu 10-11 (jangan dibaca dulu kalau mau latihan menemukannya).
    fail_p = np.full(n_tx, 0.03)
    fail_p = np.where((method == "virtual_account") & (hours >= 20), 0.15, fail_p)
    r = rng.random(n_tx)
    status = np.where(r < fail_p, "failed",
                      np.where(r > 0.99, "pending", "success"))

    df = pd.DataFrame({
        "account_id": accounts["account_id"].to_numpy()[acc_idx],
        "merchant_id": merchant_ids,
        "transaction_date": ts,
        "amount": amount,
        "currency": "IDR",
        "payment_method": method,
        "channel": channel,
        "status": status,
    }).sort_values("transaction_date").reset_index(drop=True)
    df.insert(0, "transaction_id", ["TRX%09d" % i for i in range(1, n_tx + 1)])
    return df


# ---------------------------------------------------------------- data kotor
def dirty_customers(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    df.loc[pick(rng, n, DIRTY["cust_email_null"]), "email"] = None
    df.loc[pick(rng, n, DIRTY["cust_city_null"]), "city"] = None

    m = pick(rng, n, DIRTY["cust_phone_format"])
    kind = rng.integers(0, 3, n)
    p = df["phone"]
    df.loc[m & (kind == 0), "phone"] = "+62" + p.str[1:]
    df.loc[m & (kind == 1), "phone"] = p.str[:4] + "-" + p.str[4:8] + "-" + p.str[8:]
    df.loc[m & (kind == 2), "phone"] = "62" + p.str[1:]

    m = pick(rng, n, DIRTY["cust_name_messy"])
    kind = rng.integers(0, 2, n)
    df.loc[m & (kind == 0), "full_name"] = df["full_name"].str.upper()
    df.loc[m & (kind == 1), "full_name"] = "  " + df["full_name"] + " "

    dup = df[pick(rng, n, DIRTY["cust_duplicate"])].copy()
    dup["email"] = dup["email"].str.upper()
    return pd.concat([df, dup], ignore_index=True).sample(
        frac=1, random_state=int(rng.integers(0, 1_000_000))).reset_index(drop=True)


def dirty_merchants(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    df.loc[pick(rng, n, DIRTY["merchant_city_null"]), "city"] = None
    m = pick(rng, n, DIRTY["merchant_category_messy"])
    df.loc[m, "category"] = df.loc[m, "category"].str.upper().str.replace("_", " ")
    return df


def dirty_transactions(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    df = df.copy()
    n = len(df)

    # tanggal: default ISO, sebagian format lain
    dt = df["transaction_date"]
    out = dt.dt.strftime("%Y-%m-%d %H:%M:%S")
    m = pick(rng, n, DIRTY["tx_date_format"])
    kind = rng.integers(0, 3, n)
    fmts = ["%d/%m/%Y %H:%M", "%Y/%m/%d", "%d-%b-%Y"]
    for k, f in enumerate(fmts):
        sel = m & (kind == k)
        out[sel] = dt[sel].dt.strftime(f)
    df["transaction_date"] = out

    # nominal negatif dan kosong
    neg = pick(rng, n, DIRTY["tx_negative_amount"])
    df.loc[neg, "amount"] = -df.loc[neg, "amount"]
    df.loc[pick(rng, n, DIRTY["tx_amount_null"]), "amount"] = np.nan

    # status tidak seragam
    variants = {
        "success": ["SUCCESS", "Success", "berhasil", "sukses ", "OK"],
        "failed": ["FAILED", "Failed", "gagal", "Gagal"],
        "pending": ["PENDING", "Pending", "menunggu"],
    }
    m = pick(rng, n, DIRTY["tx_status_variant"])
    for canon, opts in variants.items():
        sel = m & (df["status"] == canon)
        df.loc[sel, "status"] = rng.choice(opts, int(sel.sum()))

    df["payment_method"] = df["payment_method"].astype(object)
    df.loc[pick(rng, n, DIRTY["tx_payment_null"]), "payment_method"] = None
    df["merchant_id"] = df["merchant_id"].astype("Int64")
    df.loc[pick(rng, n, DIRTY["tx_merchant_null"]), "merchant_id"] = pd.NA

    dup = df[pick(rng, n, DIRTY["tx_duplicate"])].copy()
    return pd.concat([df, dup], ignore_index=True).sample(
        frac=1, random_state=int(rng.integers(0, 1_000_000))).reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generator data sintetis fintech")
    ap.add_argument("--customers", type=int, default=20_000)
    ap.add_argument("--merchants", type=int, default=500)
    ap.add_argument("--transactions", type=int, default=500_000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=OUTPUT_DIR)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    fake = Faker("id_ID")
    Faker.seed(args.seed)

    customers = make_customers(args.customers, rng, fake)
    accounts = make_accounts(customers, rng)
    merchants = make_merchants(args.merchants, rng, fake)
    tx = make_transactions(accounts, customers, args.merchants,
                           args.transactions, rng)

    tables = {
        "customers": dirty_customers(customers, rng),
        "accounts": accounts,
        "merchants": dirty_merchants(merchants, rng),
        "transactions": dirty_transactions(tx, rng),
    }

    args.out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        path = args.out / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8")
        print(f"{name:13s} {len(df):>9,d} baris -> {path}")


if __name__ == "__main__":
    main()
