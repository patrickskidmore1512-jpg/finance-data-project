# Changelog

## [v0.1.0] - 2026-12-28
### Added
- Initialized repository structure (`data/raw`, `data/processed`, `src`, `sql`, `bi`, `tests`, `docs/screenshots`).
- Added `.gitignore` and project changelog.
# Changelog

All notable changes to the **Finance Audit & Spend Variance Pipeline** are documented here.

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