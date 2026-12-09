# Fintech Transaction Data Pipeline

Pipeline ETL end-to-end untuk data transaksi fintech (data **sintetis**) menggunakan SQL Server (T-SQL) dan Python.

> Status: sedang dibangun (minggu 1 dari 12)

## Masalah yang diselesaikan
(Tulis 2-3 kalimat: data transaksi mentah kotor, tim bisnis butuh metrik yang konsisten dan dapat dipercaya.)

## Arsitektur
(Tambahkan diagram alur di `docs/` lalu tautkan di sini: raw -> staging -> dw -> dashboard)

## Tech stack
- SQL Server Developer Edition, T-SQL
- Python 3.11+, pandas, SQLAlchemy, pyodbc
- Power BI / Excel
- pytest

## Struktur repo
```
sql/             skema, query analisis, stored procedure
etl/             extract, transform, load, validasi
data_generator/  pembuat data sintetis
docs/            data dictionary, diagram, definisi metrik
dashboard/       file dashboard + screenshot
tests/           pengujian kualitas data
```

## Cara menjalankan
(Diisi seiring perkembangan proyek.)

## Temuan utama
(Diisi setelah analisis selesai.)

## Keputusan desain
(Contoh: mengapa DECIMAL bukan FLOAT, mengapa pipeline idempotent.)

## Catatan data
Seluruh data dibuat secara sintetis dengan Faker dan numpy. Tidak ada data nasabah asli.
