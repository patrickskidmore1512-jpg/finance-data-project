CREATE OR REPLACE TABLE dim_cost_centre AS
SELECT
    CAST(cost_centre_id AS VARCHAR) AS cost_centre_id,
    CAST(cost_centre_name AS VARCHAR) AS cost_centre_name,
    CAST(department AS VARCHAR) AS department,
    CAST(region AS VARCHAR) AS region,
    CAST(owner AS VARCHAR) AS owner
FROM raw_cost_centre;

CREATE OR REPLACE TABLE dim_vendor AS
SELECT
    CAST(vendor_id AS VARCHAR) AS vendor_id,
    CAST(vendor_name AS VARCHAR) AS vendor_name,
    CAST(payment_terms_days AS INTEGER) AS payment_terms_days,
    UPPER(TRIM(CAST(currency AS VARCHAR))) AS currency,
    CAST(preferred_flag AS INTEGER) AS preferred_flag
FROM raw_vendor;

CREATE OR REPLACE TABLE fact_po_lines_clean AS
SELECT
    CAST(po_id AS VARCHAR) AS po_id,
    CAST(po_line_id AS VARCHAR) AS po_line_id,
    CAST(po_date AS DATE) AS po_date,
    strftime(CAST(po_date AS DATE), '%Y-%m') AS fiscal_period,
    CAST(vendor_id AS VARCHAR) AS vendor_id,
    CAST(cost_centre_id AS VARCHAR) AS cost_centre_id,
    CAST(item_code AS VARCHAR) AS item_code,
    CAST(qty_ordered AS INTEGER) AS qty_ordered,
    CAST(qty_received AS INTEGER) AS qty_received,
    CAST(unit_price_contract AS DOUBLE) AS unit_price_contract,
    CAST(unit_price_std AS DOUBLE) AS unit_price_std,
    (CAST(qty_received AS INTEGER) - CAST(qty_ordered AS INTEGER)) AS qty_receipt_variance,
    CAST(qty_received AS INTEGER) * CAST(unit_price_std AS DOUBLE) AS gr_value_std,
    CASE
        WHEN CAST(qty_received AS INTEGER) > CAST(qty_ordered AS INTEGER) THEN 'OVER_RECEIVED'
        WHEN CAST(qty_received AS INTEGER) < CAST(qty_ordered AS INTEGER) THEN 'PARTIAL_RECEIPT'
        ELSE 'FULL_RECEIPT'
    END AS receipt_status
FROM raw_po_lines;

CREATE OR REPLACE TABLE fact_invoices_enriched AS
WITH bounds AS (
    SELECT MAX(CAST(invoice_date AS DATE)) AS as_of_date
    FROM raw_invoices
),
po_ref AS (
    SELECT
        po_id,
        po_line_id,
        AVG(unit_price_contract) AS unit_price_contract,
        AVG(unit_price_std) AS unit_price_std,
        SUM(qty_received) AS qty_received
    FROM fact_po_lines_clean
    GROUP BY po_id, po_line_id
)
SELECT
    CAST(i.invoice_id AS VARCHAR) AS invoice_id,
    CAST(i.po_id AS VARCHAR) AS po_id,
    CAST(i.po_line_id AS VARCHAR) AS po_line_id,
    CAST(i.vendor_id AS VARCHAR) AS vendor_id,
    CAST(i.cost_centre_id AS VARCHAR) AS cost_centre_id,
    CAST(i.invoice_date AS DATE) AS invoice_date,
    strftime(CAST(i.invoice_date AS DATE), '%Y-%m') AS fiscal_period,
    CAST(i.due_date AS DATE) AS due_date,
    TRY_CAST(NULLIF(CAST(i.paid_date AS VARCHAR), '') AS DATE) AS paid_date,
    CAST(i.qty_invoiced AS INTEGER) AS qty_invoiced,
    CAST(i.unit_price_invoiced AS DOUBLE) AS unit_price_invoiced,
    CAST(i.qty_invoiced AS INTEGER) * CAST(i.unit_price_invoiced AS DOUBLE) AS invoice_amount,
    UPPER(TRIM(CAST(i.status AS VARCHAR))) AS status,
    p.unit_price_contract,
    p.unit_price_std,
    (CAST(i.unit_price_invoiced AS DOUBLE) - p.unit_price_contract) * CAST(i.qty_invoiced AS INTEGER) AS ppv_vs_contract,
    (CAST(i.unit_price_invoiced AS DOUBLE) - p.unit_price_std) * CAST(i.qty_invoiced AS INTEGER) AS ppv_vs_std,
    CASE
        WHEN UPPER(TRIM(CAST(i.status AS VARCHAR))) = 'PAID' THEN 0
        ELSE GREATEST(0, DATE_DIFF('day', CAST(i.due_date AS DATE), b.as_of_date))
    END AS days_past_due,
    CASE
        WHEN UPPER(TRIM(CAST(i.status AS VARCHAR))) = 'PAID' THEN 'Paid'
        WHEN DATE_DIFF('day', CAST(i.due_date AS DATE), b.as_of_date) <= 0 THEN 'Current'
        WHEN DATE_DIFF('day', CAST(i.due_date AS DATE), b.as_of_date) <= 30 THEN '1-30 Days'
        WHEN DATE_DIFF('day', CAST(i.due_date AS DATE), b.as_of_date) <= 60 THEN '31-60 Days'
        WHEN DATE_DIFF('day', CAST(i.due_date AS DATE), b.as_of_date) <= 90 THEN '61-90 Days'
        ELSE '90+ Days'
    END AS aging_bucket,
    CASE
        WHEN CAST(i.qty_invoiced AS INTEGER) > COALESCE(p.qty_received, 0) THEN TRUE
        ELSE FALSE
    END AS over_billed_flag
FROM raw_invoices i
CROSS JOIN bounds b
LEFT JOIN po_ref p
    ON i.po_id = p.po_id
   AND i.po_line_id = p.po_line_id;

CREATE OR REPLACE TABLE mart_budget_vs_actual AS
WITH budget_agg AS (
    SELECT
        CAST(fiscal_period AS VARCHAR) AS fiscal_period,
        CAST(cost_centre_id AS VARCHAR) AS cost_centre_id,
        SUM(CAST(budget_amount AS DOUBLE)) AS budget_amount
    FROM raw_budget
    GROUP BY 1, 2
),
actual_agg AS (
    SELECT
        fiscal_period,
        cost_centre_id,
        SUM(invoice_amount) AS actual_invoice_amount,
        SUM(ppv_vs_contract) AS total_ppv_contract,
        SUM(ppv_vs_std) AS total_ppv_std
    FROM fact_invoices_enriched
    GROUP BY 1, 2
)
SELECT
    COALESCE(b.fiscal_period, a.fiscal_period) AS fiscal_period,
    COALESCE(b.cost_centre_id, a.cost_centre_id) AS cost_centre_id,
    COALESCE(b.budget_amount, 0.0) AS budget_amount,
    COALESCE(a.actual_invoice_amount, 0.0) AS actual_invoice_amount,
    COALESCE(a.actual_invoice_amount, 0.0) - COALESCE(b.budget_amount, 0.0) AS variance_amount,
    CASE
        WHEN COALESCE(b.budget_amount, 0.0) = 0 THEN NULL
        ELSE (COALESCE(a.actual_invoice_amount, 0.0) - COALESCE(b.budget_amount, 0.0)) / b.budget_amount
    END AS variance_pct,
    COALESCE(a.total_ppv_contract, 0.0) AS total_ppv_contract,
    COALESCE(a.total_ppv_std, 0.0) AS total_ppv_std
FROM budget_agg b
FULL OUTER JOIN actual_agg a
    ON b.fiscal_period = a.fiscal_period
   AND b.cost_centre_id = a.cost_centre_id;
