import pandas as pd

inv = pd.read_csv("data/processed/fact_invoices.csv")
exc = pd.read_csv("data/processed/exceptions.csv")

print("=== SPEND OVERVIEW ===")
print(f"Total clean invoices: {len(inv):,}")
print(f"Total spend: £{inv['amount'].sum():,.2f}")
print(f"Mean invoice: £{inv['amount'].mean():,.2f} | Median: £{inv['amount'].median():,.2f}")
print(f"Price jump flags (>10% MoM): {int(inv['price_jump_flag'].sum()):,}")

print("\n=== TOP 5 VENDORS BY SPEND ===")
print(inv.groupby("vendor")["amount"].sum().sort_values(ascending=False).head(5).round(2))

print("\n=== EXCEPTIONS BY REASON ===")
print(exc["reject_reason"].value_counts())
