import duckdb

con = duckdb.connect("data/processed/finance.duckdb")

con.execute("""
CREATE OR REPLACE TABLE dim_vendor AS
WITH caps AS (
    SELECT
        LOWER(TRIM(vendor)) AS vendor,
        CAST(monthly_cap AS DOUBLE) AS base_monthly_cap
    FROM read_csv_auto('data/processed/budget_caps_clean.csv', header=true)
)
SELECT
    vendor,
    base_monthly_cap,
    CASE
        WHEN vendor IN ('octopus energy', 'thames water', 'vodafone business') THEN 'Utilities & Telecom'
        WHEN vendor IN ('aws uk', 'snowflake', 'cloudflare', 'vercel', 'datadog', 'sentry') THEN 'Cloud & Infra'
        ELSE 'SaaS & Tools'
    END AS category,
    CASE
        WHEN vendor IN ('aws uk', 'snowflake', 'stripe fees') THEN 'Usage'
        WHEN vendor IN ('octopus energy', 'thames water') THEN 'Metered'
        ELSE 'Subscription'
    END AS billing_model,
    CASE
        WHEN vendor IN ('aws uk', 'snowflake', 'datadog', 'sentry', 'cloudflare', 'github', 'linear', 'postman', 'okta', 'vercel') THEN 'Platform Eng'
        WHEN vendor IN ('hubspot', 'canva') THEN 'Growth & Ops'
        WHEN vendor IN ('xero') THEN 'Finance'
        ELSE 'Workplace IT'
    END AS contract_owner,
    CASE
        WHEN vendor IN ('octopus energy', 'thames water', 'stripe fees') THEN FALSE
        ELSE TRUE
    END AS auto_renew_flag,
    CASE
        WHEN vendor IN ('octopus energy', 'thames water') THEN 14
        WHEN vendor IN ('aws uk', 'snowflake', 'hubspot') THEN 45
        ELSE 30
    END AS payment_terms_days
FROM caps;

CREATE OR REPLACE TABLE fact_invoices AS
WITH staged AS (
    SELECT
        LOWER(TRIM(vendor)) AS vendor,
        CAST(invoice_date AS DATE) AS invoice_date,
        DATE_TRUNC('month', CAST(invoice_date AS DATE)) AS month_start,
        strftime(CAST(invoice_date AS DATE), '%Y-%m') AS fiscal_month,
        CAST(amount AS DOUBLE) AS amount,
        UPPER(TRIM(currency)) AS currency,
        TRIM(notes) AS notes,
        TRIM(raw_row_hash) AS raw_row_hash
    FROM read_csv_auto('data/processed/invoices_clean.csv', header=true)
),
deduped AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY vendor, invoice_date, amount, currency
            ORDER BY raw_row_hash
        ) AS rn
    FROM staged
),
clean_inv AS (
    SELECT
        ROW_NUMBER() OVER (ORDER BY invoice_date, vendor, amount, raw_row_hash) AS invoice_id,
        vendor,
        invoice_date,
        month_start,
        fiscal_month,
        amount,
        currency,
        notes,
        raw_row_hash
    FROM deduped
    WHERE rn = 1
)
SELECT
    invoice_id,
    vendor,
    invoice_date,
    month_start,
    fiscal_month,
    amount,
    currency,
    notes,
    raw_row_hash,
    LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id) AS prev_amount,
    ROUND(amount - LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id), 2) AS mom_delta,
    CASE
        WHEN LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id) IS NULL THEN NULL
        ELSE ROUND(
            (amount - LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id))
            / LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id) * 100,
            1
        )
    END AS mom_pct_change,
    CASE
        WHEN COALESCE(
            (amount - LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id))
            / NULLIF(LAG(amount) OVER (PARTITION BY vendor ORDER BY invoice_date, invoice_id), 0),
            0
        ) > 0.10 THEN TRUE
        ELSE FALSE
    END AS price_jump_flag
FROM clean_inv;

CREATE OR REPLACE TABLE fact_budget_monthly AS
WITH months AS (
    SELECT DISTINCT month_start, fiscal_month
    FROM fact_invoices
)
SELECT
    v.vendor,
    m.month_start,
    m.fiscal_month,
    -- Example 2026 inflation/renewal uplift of 5% on caps so budget tracks over time
    ROUND(
        v.base_monthly_cap * CASE WHEN YEAR(m.month_start) >= 2026 THEN 1.05 ELSE 1.00 END,
        2
    ) AS monthly_cap
FROM dim_vendor v
CROSS JOIN months m;

CREATE OR REPLACE TABLE dim_date AS
WITH bounds AS (
    SELECT MIN(invoice_date) AS min_d, MAX(invoice_date) AS max_d
    FROM fact_invoices
)
SELECT
    CAST(d AS DATE) AS date_key,
    YEAR(d) AS year,
    MONTH(d) AS month_num,
    DATE_TRUNC('month', CAST(d AS DATE)) AS month_start,
    strftime(d, '%Y-%m') AS fiscal_month,
    strftime(d, '%b %Y') AS month_label,
    (YEAR(d) * 100 + MONTH(d)) AS year_month_sort,
    CASE WHEN MONTH(d) >= 4 THEN YEAR(d) ELSE YEAR(d) - 1 END AS uk_fy_start,
    'Q' || CAST(((MONTH(d) - 1) / 3 + 1) AS VARCHAR) AS calendar_qtr,
    CASE WHEN d = LAST_DAY(d) THEN TRUE ELSE FALSE END AS is_month_end
FROM bounds, generate_series(min_d, max_d, INTERVAL 1 DAY) AS t(d);

COPY dim_vendor TO 'data/processed/dim_vendor.csv' (HEADER, DELIM ',');
COPY fact_budget_monthly TO 'data/processed/fact_budget_monthly.csv' (HEADER, DELIM ',');
COPY fact_invoices TO 'data/processed/fact_invoices.csv' (HEADER, DELIM ',');
COPY dim_date TO 'data/processed/dim_date.csv' (HEADER, DELIM ',');
""")

for tbl in ["dim_vendor", "fact_budget_monthly", "fact_invoices", "dim_date"]:
    cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    print(f"{tbl}: {cnt:,}")
