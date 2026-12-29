# Finance Audit & Spend Variance Pipeline — Setup & Build Log

## 1. Project Folder & Structure in VS Code

- Created the project folder in `Documents`: `Finance Project`
- Opened the folder in VS Code and used the built-in PowerShell terminal (`` Ctrl + ` ``).
- Created the project subfolders:
  - `data\raw`, `data\processed`, `src`, `sql`, `bi`, `docs\screenshots`, `tests`

## 2. `.gitignore` Setup

- Created `.gitignore` in the root folder to keep local environments, caches, databases, temporary Power BI files, raw/processed data, and OS files out of Git:
  - `.venv/`, `__pycache__/`, `*.pyc`, `*.duckdb`, `*.duckdb.wal`, `*.pbit`, `~$*.pbix`, `.DS_Store`, `Thumbs.db`, `data/raw/`, `data/processed/`

## 3. Python Check & Virtual Environment

- Checked Python was installed (`python --version`).
- Created and activated the `.venv` virtual environment (using a process-scoped PowerShell execution policy bypass).
- Installed `pandas`, `numpy`, and `duckdb`.

## 4. Day 1 Prototype — Superseded

- Built an initial seeded synthetic generator (`src\generate_sample_data.py`) creating five CSVs under `data\raw\` (`dim_cost_centre.csv`, `dim_vendor.csv`, `fact_budget.csv`, `fact_po_lines.csv`, `fact_invoices.csv`), fixed `.dt.strftime()` formatting errors, loaded them via `src\ingest.py` into `data\processed\finance.duckdb`, and committed to `main` (`2aafffd`).
- *Status:* **Retired / Superseded** on Day 2 when the project pivoted to a tighter, interview-focused audit & bouncer pipeline.

## 5. Audit Pipeline & Python Cleaning (`src\generate_audit_data.py` + `src\bounce_invoices.py`)

- Built a 15,000-row synthetic audit dataset under `data\raw\`:
  - `invoices_raw.csv` (15,000 rows with intentional dirty data: mixed dates, currency symbols, missing vendors, duplicates, non-positive amounts)
  - `budget_caps.csv` (40 vendor monthly budget caps)
- Built `src\bounce_invoices.py` to:
  - Ingest both raw CSVs strictly as strings (`dtype=str`) to prevent silent type corruption.
  - Strip currency symbols, commas, and whitespace (`£`, `$`, `€`) and coerce invalid numbers to `NaN` (`errors="coerce"`).
  - Parse mixed ISO (`YYYY-MM-DD`) and UK (`DD/MM/YYYY`) date formats via `fillna` fallback.
  - Generate SHA-256 `raw_row_hash` IDs for full auditability.
  - Route invalid rows to `data\processed\exceptions.csv` with explicit `reject_reason` flags instead of dropping them.
  - Enforce row conservation with `assert len(clean) + len(exceptions) == len(raw)`:
    - `raw = 15,000 | clean = 13,110 | exceptions = 1,890`

## 6. DuckDB Star Schema & Mart Generation (`src\build_marts.py`)

- Built `data\processed\finance.duckdb` from the clean staging files (`invoices_clean.csv`, `budget_caps_clean.csv`) and exported 4 modeled star-schema tables (plus standalone `exceptions.csv`) ready for Power BI:
  - `dim_vendor.csv` — 40 rows
  - `dim_date.csv` — 1,093 rows (continuous daily calendar spine via `generate_series` with `year_month_sort`)
  - `fact_invoices.csv` — 12,454 rows (deduplicated with `ROW_NUMBER()` and flagged for `>10%` MoM increases using `LAG()` + `NULLIF`)
  - `fact_budget_monthly.csv` — 1,440 rows (separated to `vendor × fiscal_month` grain to prevent double-counting budget caps)

## 7. Exploratory Data Analysis (`src\stats_summary.py`)

- Verified pipeline totals, distribution skew, top vendors, and exception drivers before loading into Power BI:
  - **Total clean invoices:** `12,454` | **Total spend:** `£1,629,033.12`
  - **Mean vs. Median invoice:** `£130.80` vs. `£71.19` (right-skewed by major cloud/SaaS vendors)
  - **Price jump flags (`>10%` MoM):** `3,023`
  - **Top 5 vendors by spend:**
    - `aws uk` — `£244,971.05`
    - `microsoft azure` — `£166,204.99`
    - `salesforce` — `£144,329.56`
    - `snowflake` — `£122,028.90`
    - `octopus energy` — `£74,655.50`
  - **Exceptions breakdown (`1,890` total):**
    - `bad_amount`: `1,561`
    - `missing_vendor|bad_date`: `215`
    - `non_positive_amount`: `95`
    - `missing_vendor|bad_date|bad_amount`: `19`

## 8. GitHub Remote Setup & Repo Hygiene

- Initialized and linked the local `Finance Project` repository to GitHub (`origin/main`) via `git remote add origin` and `git push -u origin main`.
- Authenticated with a GitHub Personal Access Token (classic) with `repo` scope (never committed to code or files).
- Cleaned up repository structure: removed the legacy `readme/` subfolder and moved documentation to the root as `README.md` (and `CHANGELOG.md`) so GitHub renders the project overview on the front page.
- Verified GitHub Push Protection (`GH013`) kept credentials out of commit history (`git reset --soft HEAD~1` + `git rm --cached`).

## 9. Power BI Dashboard Build & Validation

- Loaded the 5 BI-ready CSVs (`dim_vendor`, `dim_date`, `fact_invoices`, `fact_budget_monthly`, `exceptions`) into Power BI Desktop (`bi\`) and built the `_Measures` table with 6 DAX measures:
  - `Actual Spend` — `SUM(fact_invoices[amount])` | Currency (`£` English UK), `0` decimals, `,` separator
  - `Budget Cap` — `SUM(fact_budget_monthly[monthly_cap])` | Currency (`£` English UK), `0` decimals, `,` separator
  - `Variance £` — `[Actual Spend] - [Budget Cap]` | Currency (`£` English UK), `0` decimals, `,` separator
  - `Variance %` — `DIVIDE([Variance £], [Budget Cap], 0)` | Percentage (`%`), `1` decimal
  - `Price Jumps` — `CALCULATE(COUNTROWS(fact_invoices), fact_invoices[price_jump_flag] = TRUE())` | Whole number, `0` decimals, `,` separator *(resolved boolean/integer type mismatch by switching `= 1` to `= TRUE()`)*
  - `Quarantined Rows` — `COUNTROWS(exceptions)` | Whole number, `0` decimals, `,` separator
- **Page 1 — `Spend vs Budget` (Complete):**
  - Configured the 4 KPI cards with **Display units: None** (*Format visual → Callout → Apply settings to: Cards → [Measure] → Value*) to eliminate default `£M`/`£K` rounding and match table totals to the exact pound:
    - **Actual Spend:** `£1,629,033`
    - **Budget Cap:** `£1,443,648`
    - **Variance £:** `£185,385`
    - **Variance %:** `12.8%`
  - Added `month_label` date slider and `category` checklist slicer (`Cloud & Infra`, `SaaS & Tools`, `Utilities & Telecom`).
  - Placed `Actual Spend and Budget Cap by Year` combo chart below the slicers for balanced spacing.
  - Built and widened the vendor breakdown table with zero column clipping, reconciled exactly against KPI cards and EDA totals.
- **Page 2 — `Anomalies & Data Quality` (Complete):**
  - Added 2 KPI cards: **Price Jumps (`3,023`)** and **Quarantined Rows (`1,890`)**.
  - Built `Price Jumps by vendor` clustered bar chart sorted highest-to-lowest.
  - Added the `exceptions` drill-down table (`vendor`, `invoice_date`, `amount`, `reject_reason`).
  - Added a `reject_reason` checklist slicer (`bad_amount`, `missing_vendor|bad_date`, `missing_vendor|bad_date|bad_amount`, `non_positive_amount`) below the exceptions table.

## 10. Final Wrap-Up & Publication (Complete)

- Saved the Power BI Desktop report (`.pbix`) in `bi\`.
- Captured clean screenshots of **Page 1 (`spend_vs_budget.png`)** and **Page 2 (`anomalies_data_quality.png`)** and committed them to `docs/screenshots/`.
- Embedded both screenshots in `README.md` under **Dashboard Preview** and updated `CHANGELOG.md` through `v0.5.0`.
- Committed and pushed all final updates to GitHub (`origin/main`).

## Dashboard Preview

### Page 1 — Spend vs Budget
![Spend vs Budget Dashboard](docs/screenshots/spend_vs_budget.png)

### Page 2 — Anomalies & Data Quality
![Anomalies & Data Quality Dashboard](docs/screenshots/anomalies_data_quality.png)