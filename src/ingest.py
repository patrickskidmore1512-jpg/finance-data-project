from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "finance.duckdb"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(DB_PATH))

files = {
    "raw_cost_centre": "dim_cost_centre.csv",
    "raw_vendor": "dim_vendor.csv",
    "raw_po_lines": "fact_po_lines.csv",
    "raw_invoices": "fact_invoices.csv",
    "raw_budget": "fact_budget.csv",
}

for table, filename in files.items():
    path = RAW_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing raw file: {path}")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT * FROM read_csv_auto('{path.as_posix()}', HEADER=TRUE, SAMPLE_SIZE=-1);
        """
    )
    count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {count:,} rows")

con.close()
