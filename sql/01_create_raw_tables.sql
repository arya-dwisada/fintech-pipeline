/*
  01_create_raw_tables.sql
  Membuat schema [raw] dan 4 tabel mentah di database fintech_dw.

  Prinsip lapisan raw:
  - Data disimpan APA ADANYA dari sumber, termasuk yang kotor.
  - Tidak ada PRIMARY KEY / UNIQUE, karena sumber boleh mengirim duplikat.
  - Kolom tanggal berupa teks (NVARCHAR) karena formatnya tidak konsisten.
  - Pembersihan dilakukan di lapisan berikutnya (staging -> dw), bukan di sini.
  - Nominal uang memakai DECIMAL, bukan FLOAT.

  Aman dijalankan ulang: tabel lama dihapus lalu dibuat lagi.
*/
USE fintech_dw;
GO

IF SCHEMA_ID('raw') IS NULL
    EXEC('CREATE SCHEMA raw');
GO

DROP TABLE IF EXISTS raw.transactions;
DROP TABLE IF EXISTS raw.accounts;
DROP TABLE IF EXISTS raw.merchants;
DROP TABLE IF EXISTS raw.customers;
GO

CREATE TABLE raw.customers (
    customer_id       INT           NULL,
    full_name         NVARCHAR(150) NULL,
    email             NVARCHAR(200) NULL,
    phone             NVARCHAR(40)  NULL,
    city              NVARCHAR(80)  NULL,
    registration_date NVARCHAR(40)  NULL,
    kyc_status        NVARCHAR(30)  NULL,
    ingested_at       DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);
GO

CREATE TABLE raw.accounts (
    account_id   INT          NULL,
    customer_id  INT          NULL,
    account_type NVARCHAR(30) NULL,
    opened_date  NVARCHAR(40) NULL,
    status       NVARCHAR(30) NULL,
    ingested_at  DATETIME2    NOT NULL DEFAULT SYSDATETIME()
);
GO

CREATE TABLE raw.merchants (
    merchant_id   INT           NULL,
    merchant_name NVARCHAR(200) NULL,
    category      NVARCHAR(60)  NULL,
    city          NVARCHAR(80)  NULL,
    ingested_at   DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);
GO

CREATE TABLE raw.transactions (
    transaction_id   NVARCHAR(30)  NULL,
    account_id       INT           NULL,
    merchant_id      INT           NULL,
    transaction_date NVARCHAR(40)  NULL,
    amount           DECIMAL(18,2) NULL,
    currency         NVARCHAR(10)  NULL,
    payment_method   NVARCHAR(30)  NULL,
    channel          NVARCHAR(30)  NULL,
    status           NVARCHAR(30)  NULL,
    ingested_at      DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);
GO

-- Cek: keempat tabel harus muncul
SELECT s.name AS [schema], t.name AS tabel
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE s.name = 'raw'
ORDER BY t.name;
GO
