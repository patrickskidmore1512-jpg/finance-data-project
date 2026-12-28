import hashlib
from pathlib import Path
import pandas as pd

raw = pd.read_csv("data/raw/invoices_raw.csv", dtype=str)
caps = pd.read_csv("data/raw/budget_caps.csv", dtype=str)

df = raw.copy()
df["vendor_clean"] = df["vendor"].fillna("").str.strip().str.lower()
df["amount_num"] = pd.to_numeric(
    df["amount"].fillna("").str.replace(r"[£$€,\s]", "", regex=True),
    errors="coerce",
)

iso_dates = pd.to_datetime(df["invoice_date"], format="%Y-%m-%d", errors="coerce")
uk_dates = pd.to_datetime(df["invoice_date"], format="%d/%m/%Y", errors="coerce")
df["invoice_date_clean"] = iso_dates.fillna(uk_dates)

def reject_reasons(row_idx: int) -> str:
    reasons = []
    if df.at[row_idx, "vendor_clean"] == "":
        reasons.append("missing_vendor")
    if pd.isna(df.at[row_idx, "invoice_date_clean"]):
        reasons.append("bad_date")
    if pd.isna(df.at[row_idx, "amount_num"]):
        reasons.append("bad_amount")
    elif df.at[row_idx, "amount_num"] <= 0:
        reasons.append("non_positive_amount")
    return "|".join(reasons)

df["reject_reason"] = [reject_reasons(i) for i in df.index]
df["raw_row_hash"] = [
    hashlib.sha256("|".join(raw.iloc[i].fillna("").astype(str)).encode("utf-8")).hexdigest()[:12]
    for i in range(len(raw))
]

bad_mask = df["reject_reason"] != ""

out_dir = Path("data/processed")
out_dir.mkdir(parents=True, exist_ok=True)

exceptions = df.loc[bad_mask, list(raw.columns) + ["reject_reason", "raw_row_hash"]].copy()

clean = df.loc[~bad_mask, ["currency", "notes", "raw_row_hash"]].copy()
clean.insert(0, "vendor", df.loc[~bad_mask, "vendor_clean"])
clean.insert(1, "invoice_date", df.loc[~bad_mask, "invoice_date_clean"].dt.strftime("%Y-%m-%d"))
clean.insert(2, "amount", df.loc[~bad_mask, "amount_num"].round(2))

assert len(clean) + len(exceptions) == len(raw), "Row conservation failed"

exceptions.to_csv(out_dir / "exceptions.csv", index=False)
clean.to_csv(out_dir / "invoices_clean.csv", index=False)
caps.assign(vendor=caps["vendor"].str.strip().str.lower()).to_csv(
    out_dir / "budget_caps_clean.csv", index=False
)

print(f"raw={len(raw)} | clean={len(clean)} | exceptions={len(exceptions)}")
