from pathlib import Path
import random
import pandas as pd

rng = random.Random(42)

vendors = {
    # Cloud & Infra
    "aws uk": (4200.0, 4500.0, "cloud hosting"),
    "snowflake": (3100.0, 3400.0, "data warehouse"),
    "microsoft azure": (2600.0, 2900.0, "cloud compute"),
    "google cloud": (1400.0, 1600.0, "analytics & bigquery"),
    "cloudflare": (420.0, 480.0, "dns & waf"),
    "datadog": (980.0, 1100.0, "observability"),
    "sentry": (280.0, 320.0, "error tracking"),
    "vercel": (340.0, 390.0, "frontend hosting"),
    "mongodb atlas": (650.0, 740.0, "managed db"),
    "fastly": (310.0, 360.0, "cdn"),
    # SaaS & Tools
    "salesforce": (3800.0, 4200.0, "crm seats"),
    "hubspot": (1250.0, 1400.0, "marketing automation"),
    "microsoft 365": (1150.0, 1280.0, "office suite"),
    "slack": (620.0, 690.0, "messaging seats"),
    "github": (580.0, 650.0, "code & actions"),
    "atlassian": (890.0, 990.0, "jira & confluence"),
    "figma": (320.0, 370.0, "design seats"),
    "notion": (260.0, 300.0, "wiki & docs"),
    "zoom": (340.0, 390.0, "video conferencing"),
    "okta": (740.0, 820.0, "sso & identity"),
    "linear": (210.0, 250.0, "issue tracking"),
    "postman": (190.0, 230.0, "api testing"),
    "docusign": (290.0, 340.0, "e-signatures"),
    "canva": (120.0, 145.0, "brand assets"),
    "xero": (180.0, 210.0, "accounting"),
    "stripe fees": (850.0, 1020.0, "payment processing"),
    "workday": (1900.0, 2150.0, "hris & payroll"),
    "bamboohr": (480.0, 540.0, "people ops"),
    "miro": (220.0, 260.0, "whiteboarding"),
    "loom": (140.0, 170.0, "async video"),
    "intercom": (680.0, 770.0, "customer support"),
    "zendesk": (790.0, 890.0, "ticketing"),
    "airtable": (310.0, 360.0, "ops databases"),
    "dbt cloud": (450.0, 520.0, "sql transforms"),
    # Utilities & Telecom
    "octopus energy": (1450.0, 1650.0, "office electricity"),
    "british gas": (820.0, 960.0, "heating & gas"),
    "thames water": (210.0, 250.0, "water & waste"),
    "vodafone business": (540.0, 620.0, "mobile & fibre"),
    "bt business": (680.0, 780.0, "leased line"),
    "ee business": (390.0, 450.0, "backup 5g"),
}

months = pd.date_range("2024-01-01", "2026-12-01", freq="MS")
base_rows = []

for vendor, (base_amt, _, note) in vendors.items():
    amt = base_amt
    for m in months:
        # Simulate multiple invoices/cost-centre splits per vendor per month (~10 rows/vendor/month)
        splits = rng.randint(8, 12)
        if rng.random() < 0.08:
            amt = round(amt * rng.uniform(1.12, 1.28), 2)  # renewal/price jump
        else:
            amt = round(max(50.0, amt * rng.uniform(0.96, 1.05)), 2)

        for s in range(splits):
            day = min(28, rng.randint(1, 28))
            dt = m.replace(day=day)
            line_amt = round(amt / splits * rng.uniform(0.85, 1.15), 2)
            base_rows.append((vendor, dt, line_amt, f"{note} - cc{s+1}"))

# Sample 14,250 unique lines + 750 exact duplicates = 15,000 raw rows
chosen = rng.sample(base_rows, min(14250, len(base_rows)))
rows = []

for vendor, dt, amt, note in chosen:
    r = rng.random()
    vendor_raw = vendor
    if r < 0.015:
        vendor_raw = ""
    elif r < 0.10:
        vendor_raw = rng.choice([vendor.upper(), f" {vendor} ", vendor.title()])

    if r < 0.015:
        date_raw = "not-a-date"
    elif rng.random() < 0.35:
        date_raw = dt.strftime("%d/%m/%Y")
    else:
        date_raw = dt.strftime("%Y-%m-%d")

    if 0.015 <= r < 0.032:
        amt_raw = rng.choice(["TBD", "N/A", ""])
    elif 0.032 <= r < 0.038:
        amt_raw = f"-{amt:.2f}"  # non-positive test
    elif rng.random() < 0.45:
        amt_raw = f"£{amt:,.2f}" if rng.random() < 0.8 else f'"{amt:,.2f}"'
    else:
        amt_raw = f"{amt:.2f}"

    rows.append({
        "vendor": vendor_raw,
        "invoice_date": date_raw,
        "amount": amt_raw,
        "currency": "GBP",
        "notes": note,
    })

dupes = rng.sample(rows, 750)
rows.extend(dupes)
rng.shuffle(rows)

raw_dir = Path("data/raw")
raw_dir.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(raw_dir / "invoices_raw.csv", index=False)

caps_df = pd.DataFrame(
    [{"vendor": v, "monthly_cap": f"{cap:.2f}"} for v, (_, cap, _) in vendors.items()]
)
caps_df.to_csv(raw_dir / "budget_caps.csv", index=False)

print(f"Wrote {len(rows):,} invoice rows and {len(caps_df)} budget caps.")
