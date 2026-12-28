from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(42)

# Dimensions
n_cc = 30
cost_centres = pd.DataFrame({
    "cost_centre_id": [f"CC-{100 + i * 10}" for i in range(n_cc)],
    "cost_centre_name": [f"Cost Centre {i+1}" for i in range(n_cc)],
    "department": rng.choice(["Operations", "Inventory", "Supply Chain", "Engineering", "Corporate"], size=n_cc),
    "region": rng.choice(["UK South", "UK Midlands", "UK West", "UK North"], size=n_cc),
    "owner": [f"Lead {i+1}" for i in range(n_cc)],
})

n_vendors = 200
vendors = pd.DataFrame({
    "vendor_id": [f"V-{i+1:04d}" for i in range(n_vendors)],
    "vendor_name": [f"Supplier {i+1:04d} Ltd" for i in range(n_vendors)],
    "payment_terms_days": rng.choice([15, 30, 45, 60, 90], size=n_vendors, p=[0.05, 0.45, 0.25, 0.20, 0.05]),
    "currency": rng.choice(["GBP", "EUR", "USD"], size=n_vendors, p=[0.75, 0.15, 0.10]),
    "preferred_flag": rng.choice([0, 1], size=n_vendors, p=[0.35, 0.65]),
})

# Budget (24 months x 30 CCs x 4 categories = 2,880 rows)
periods = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)]
categories = ["Direct Materials", "MRO Spares", "Freight", "Calibration"]
budget_rows = [
    (p, cc, cat, round(float(rng.integers(15000, 90000)), 2))
    for p in periods
    for cc in cost_centres["cost_centre_id"]
    for cat in categories
]
budget_df = pd.DataFrame(budget_rows, columns=["fiscal_period", "cost_centre_id", "category", "budget_amount"])

# PO lines (35,000 rows)
n_po = 35000
po_dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 720, size=n_po), unit="D")
cc_ids = rng.choice(cost_centres["cost_centre_id"], size=n_po)
v_ids = rng.choice(vendors["vendor_id"], size=n_po)
items = rng.choice([f"ITM-{k:03d}" for k in range(1, 121)], size=n_po)
qty_ord = rng.integers(5, 500, size=n_po)

receive_ratio = np.where(
    rng.random(n_po) < 0.10,
    rng.uniform(1.05, 1.35, size=n_po),   # GRNI / over-receipt candidates
    rng.uniform(0.70, 1.00, size=n_po),
)
qty_rec = np.round(qty_ord * receive_ratio).astype(int)

std_price = np.round(rng.uniform(25, 800, size=n_po), 2)
contract_price = np.round(std_price * rng.uniform(0.90, 1.08, size=n_po), 2)

po_df = pd.DataFrame({
    "po_id": [f"PO-{100000 + (i // 3)}" for i in range(n_po)],
    "po_line_id": [f"L-{(i % 3) + 1}" for i in range(n_po)],
    "po_date": pd.to_datetime(po_dates).strftime("%Y-%m-%d"),
    "vendor_id": v_ids,
    "cost_centre_id": cc_ids,
    "item_code": items,
    "qty_ordered": qty_ord,
    "qty_received": qty_rec,
    "unit_price_contract": contract_price,
    "unit_price_std": std_price,
})

# Invoices (~86% of PO lines)
terms_map = vendors.set_index("vendor_id")["payment_terms_days"].to_dict()
mask = rng.random(n_po) >= 0.14
po_sub = po_df.loc[mask].reset_index(drop=True)
n_inv = len(po_sub)

inv_offsets = rng.integers(2, 35, size=n_inv)
inv_dates = pd.to_datetime(po_sub["po_date"]) + pd.to_timedelta(inv_offsets, unit="D")
terms_arr = po_sub["vendor_id"].map(terms_map).to_numpy()
due_dates = inv_dates + pd.to_timedelta(terms_arr, unit="D")

price_mult = np.where(rng.random(n_inv) < 0.08, rng.uniform(1.08, 1.30, size=n_inv), rng.uniform(0.96, 1.05, size=n_inv))
unit_inv = np.round(po_sub["unit_price_contract"].to_numpy() * price_mult, 2)
qty_inv = np.maximum(1, np.round(po_sub["qty_received"].to_numpy() * rng.uniform(0.85, 1.06, size=n_inv)).astype(int))

status_roll = rng.random(n_inv)
status = np.where(status_roll < 0.68, "PAID", np.where(status_roll < 0.86, "OPEN", "OVERDUE"))
paid_offsets = rng.integers(-12, 30, size=n_inv)
paid_date = np.where(
    status == "PAID",
    (due_dates + pd.to_timedelta(paid_offsets, unit="D")).dt.strftime("%Y-%m-%d"),
    "",
)

inv_df = pd.DataFrame({
    "invoice_id": [f"INV-{500000 + i}" for i in range(n_inv)],
    "po_id": po_sub["po_id"].to_numpy(),
    "po_line_id": po_sub["po_line_id"].to_numpy(),
    "vendor_id": po_sub["vendor_id"].to_numpy(),
    "cost_centre_id": po_sub["cost_centre_id"].to_numpy(),
    "invoice_date": inv_dates.dt.strftime("%Y-%m-%d"),
    "due_date": due_dates.dt.strftime("%Y-%m-%d"),
    "paid_date": paid_date,
    "qty_invoiced": qty_inv,
    "unit_price_invoiced": unit_inv,
    "status": status,
})

cost_centres.to_csv(RAW_DIR / "dim_cost_centre.csv", index=False)
vendors.to_csv(RAW_DIR / "dim_vendor.csv", index=False)
budget_df.to_csv(RAW_DIR / "fact_budget.csv", index=False)
po_df.to_csv(RAW_DIR / "fact_po_lines.csv", index=False)
inv_df.to_csv(RAW_DIR / "fact_invoices.csv", index=False)

for p in sorted(RAW_DIR.glob("*.csv")):
    print(f"{p.name}: {sum(1 for _ in open(p)) - 1:,} rows")



