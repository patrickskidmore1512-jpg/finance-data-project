
Finance Project - Day 1 Setup & Build Log

1. Project folder & structure in VS Code
   - Created the project folder in Documents: Finance Project
   - Opened the folder in VS Code and opened the built-in PowerShell terminal (Ctrl + `).
   - Created the project subfolders:
     data\raw, data\processed, src, sql, bi, docs\screenshots, tests

2. .gitignore setup
   - Created .gitignore in the root folder to keep local environment, cache, database, temp Power BI, and OS files out of Git:
     .venv/, __pycache__/, *.pyc, *.duckdb, *.duckdb.wal, *.pbit, ~$*.pbix, .DS_Store, Thumbs.db

3. Python check & virtual environment
   - Checked Python was installed (python --version).
   - Installed pandas and numpy.
   - Created and activated the .venv virtual environment (using a process-scoped PowerShell execution policy bypass) and installed duckdb.

4. Data generation (src\generate_sample_data.py)
   - Built a seeded synthetic generator to create five CSVs under data\raw\:
     - dim_cost_centre.csv (30 rows)
     - dim_vendor.csv (200 rows)
     - fact_budget.csv (2,880 rows)
     - fact_po_lines.csv (35,000 rows)
     - fact_invoices.csv (30,171 rows)
   - Fixed Pandas Series .dt.strftime() errors on paid_date, invoice_date, and due_date, then re-ran the script.

5. DuckDB ingestion & Git commit
   - Built and ran src\ingest.py to load all five CSVs into raw_* tables inside data\processed\finance.duckdb.
   - Verified the tables and row counts in DuckDB.
   - Committed src\generate_sample_data.py and src\ingest.py to main (2aafffd).

