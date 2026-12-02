"""
clean_data.py  -  Step 2: clean the raw Superstore CSV.
Input : data/raw/superstore-dataset.csv   (dirty)
Output: data/superstore_clean.csv         (clean, used by app.py)
"""
from pathlib import Path
import numpy as np
import pandas as pd

# ---------- 0. Paths (relative, so it works on any machine / cloud) ----------
BASE = Path(__file__).parent
RAW = BASE / "data" / "raw" / "superstore-dataset.csv"
OUT = BASE / "data" / "superstore_clean.csv"

df = pd.read_csv(RAW)
log = {"rows_raw": len(df)}

# ---------- 1. Remove duplicate rows ----------
# 'Row ID' is unique per line in the original data, so a repeated
# Row ID is a duplicated line (some copies differ only in letter case).
df = df.drop_duplicates(subset="Row ID", keep="first")
log["duplicates_removed"] = log["rows_raw"] - len(df)

# ---------- 2. Fix text columns ----------
# Segment: 'CONSUMER' / 'consumer' / 'Consumer'  ->  'Consumer'
df["Segment"] = df["Segment"].str.strip().str.title()

# Category: has typos ('Offcie Supplies', 'Furnitures', 'Tech') and blanks.
# But every Sub-Category belongs to exactly ONE category, so we rebuild
# Category from Sub-Category. This fixes typos AND missing values together.
cat_map = {
    "Furniture":       ["Bookcases", "Chairs", "Furnishings", "Tables"],
    "Office Supplies": ["Appliances", "Art", "Binders", "Envelopes", "Fasteners",
                        "Labels", "Paper", "Storage", "Supplies"],
    "Technology":      ["Accessories", "Copiers", "Machines", "Phones"],
}
sub_to_cat = {sub: cat for cat, subs in cat_map.items() for sub in subs}
log["category_fixed"] = int((df["Category"] != df["Sub-Category"].map(sub_to_cat)).sum())
df["Category"] = df["Sub-Category"].map(sub_to_cat)

# Product Name: same product appears with extra spaces / different case.
# Strip spaces, then give every Product ID its most common spelling.
df["Product Name"] = df["Product Name"].str.replace(r"\s+", " ", regex=True).str.strip()
df["Product Name"] = df.groupby("Product ID")["Product Name"].transform(lambda s: s.mode().iat[0])

# Ship Mode: missing -> 'Unknown' (keeps the row, we only lose a label)
log["shipmode_missing"] = int(df["Ship Mode"].isna().sum())
df["Ship Mode"] = df["Ship Mode"].fillna("Unknown")

# ---------- 3. Dates: text -> real datetime ----------
df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y")

# ---------- 4. Numbers ----------
# 4a. Sales is text like '$10.27' -> remove '$' and convert to float
df["Sales"] = pd.to_numeric(
    df["Sales"].astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False),
    errors="coerce",
)
# 4b. Fake placeholder values (999999, 0 or negative) are NOT real sales -> NaN
df.loc[(df["Sales"] >= 999999) | (df["Sales"] <= 0), "Sales"] = np.nan

# 4c. Quantity can't be negative -> take the absolute value (-2 -> 2)
log["negative_qty_fixed"] = int((df["Quantity"] < 0).sum())
df["Quantity"] = df["Quantity"].abs()

# 4d. Fill missing Sales using the product's normal unit price:
#     Sales = unit_price * Quantity * (1 - Discount)
unit_price = df["Sales"] / (df["Quantity"] * (1 - df["Discount"]))
median_price = unit_price.groupby(df["Product ID"]).transform("median")
estimated = median_price * df["Quantity"] * (1 - df["Discount"])
log["sales_missing_before"] = int(df["Sales"].isna().sum())
df["Sales"] = df["Sales"].fillna(estimated)
log["sales_still_missing_dropped"] = int(df["Sales"].isna().sum())
df = df.dropna(subset=["Sales"])

# 4e. Profit missing: can't be recovered honestly -> drop those rows
log["profit_missing_dropped"] = int(df["Profit"].isna().sum())
df = df.dropna(subset=["Profit"])

# ---------- 5. New columns the dashboard needs ----------
df["Year"] = df["Order Date"].dt.year
df["Quarter"] = df["Order Date"].dt.quarter
df["Month"] = df["Order Date"].dt.month
df["YearMonth"] = df["Order Date"].dt.to_period("M").astype(str)   # '2017-03'
df["Margin_Pct"] = (df["Profit"] / df["Sales"] * 100).round(2)
df["Ship_Days"] = (df["Ship Date"] - df["Order Date"]).dt.days

# ---------- 6. Drop columns we don't use, then save ----------
df = df.drop(columns=["Postal Code", "Country"])          # 515 blanks / constant
df = df.sort_values("Order Date").reset_index(drop=True)
df["Sales"] = df["Sales"].round(2)
df.to_csv(OUT, index=False)

log["rows_clean"] = len(df)
print("CLEANING REPORT")
for k, v in log.items():
    print(f"  {k:30s}: {v}")
