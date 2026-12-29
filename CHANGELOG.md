# Changelog

All notable changes to the **Finance Audit & Spend Variance Pipeline** are documented here.

## [0.5.0] - 2026-12-29
### Added
- Built the 2-page Power BI Desktop dashboard (`bi/`) connected to the 5 BI-ready CSVs (`dim_vendor`, `dim_date`, `fact_invoices`, `fact_budget_monthly`, `exceptions`).
- Created `_Measures` table with 6 DAX measures: `Actual Spend`, `Budget Cap`, `Variance £`, `Variance %`, `Price Jumps`, and `Quarantined Rows`.
- **Page 1 (`Spend vs Budget`):** 4 KPI cards (`£1,629,033` Actual Spend, `£1,443,648` Budget Cap, `£185,385` Variance £, `12.8%` Variance %), `month_label` date slider, `category` checklist slicer, `Actual Spend and Budget Cap by Year` combo chart, and full vendor breakdown table.
- **Page 2 (`Anomalies & Data Quality`):** 2 KPI cards (`3,023` Price Jumps, `1,890` Quarantined Rows), `Price Jumps by vendor` clustered bar chart, `exceptions` drill-down table (`vendor`, `invoice_date`, `amount`, `reject_reason`), and `reject_reason` checklist slicer.

### Fixed
- Resolved Power BI new Card visual rounding (`£2M` / `£1M` → exact GBP) by setting **Display units** to **None** under *Format visual → Callout → Apply settings to: Cards → [Measure] → Value*.
- Standardised measure formatting: Currency (`£` English UK, `0` decimals) for spend/budget/variance £; Percentage (`1` decimal) for `Variance %`; Whole number with `,` separator for anomaly counts.
- Fixed DAX type mismatch in `Price Jumps` measure by comparing `fact_invoices[price_jump_flag] = TRUE()` instead of `= 1`.
- Adjusted Page 1 layout spacing and table column widths to eliminate clipping and reconcile card totals exactly with table totals.

## [0.4.0] - 2026-12-28
### Added
- Linked local `Finance Project` repository to GitHub (`origin/main`) using Personal Access Token (classic) authentication.
- Added root `README.md` and `CHANGELOG.md` documentation.

### Changed
- Removed legacy `readme/` subfolder and moved documentation to root as `README.md` (`git mv README.md.txt README.md`) so GitHub renders it automatically.

### Security
- Removed accidentally staged `token.txt` from commit history (`git reset --soft HEAD~1` and `git rm --cached`) after GitHub Push Protection (`GH013`) blocked the push.

## [0.3.0] - 2026-12-27
### Added
- Built `src/stats_summary.py` for exploratory data analysis across clean invoices and quarantined exceptions.
- Verified key pipeline metrics: `12,454` deduplicated invoices, `£1,629,033.12` total spend, `£130.80` mean vs. `£71.19` median, `3,023` MoM price-jump flags (`>10%`), and `1,890` exceptions (`bad_amount` top driver at `1,561`).

## [0.2.0] - 2026-12-26
### Added
- Built `src/generate_audit_data.py` to create a 15,000-row synthetic audit dataset (`invoices_raw.csv`) with intentional data quality issues plus `budget_caps.csv` (40 vendor monthly caps).
- Built `src/bounce_invoices.py` with strict string ingestion (`dtype=str`), currency/date normalisation, SHA-256 `raw_row_hash` IDs, explicit quarantine routing to `exceptions.csv`, and row-conservation assertion (`15,000 = 13,110 clean + 1,890 exceptions`).
- Built `src/build_marts.py` to generate DuckDB star-schema tables (`dim_vendor.csv`: 40, `dim_date.csv`: 1,093, `fact_invoices.csv`: 12,454 deduplicated with `ROW_NUMBER()` and `LAG()`/`NULLIF` price jumps, `fact_budget_monthly.csv`: 1,440 at `vendor × fiscal_month` grain).

### Changed
- Retired Day 1 prototype (`src/generate_sample_data.py` and `src/ingest.py`) in favour of the interview-focused audit & bouncer pipeline.

## [0.1.0] - 2026-12-25
### Added
- Initialised `Finance Project` folder structure (`data/raw`, `data/processed`, `src`, `sql`, `bi`, `docs/screenshots`, `tests`), `.gitignore`, and Python `.venv` (`pandas`, `numpy`, `duckdb`).
- Built Day 1 synthetic data prototype (`generate_sample_data.py` and `ingest.py`) and initial DuckDB load (commit `2aafffd`).