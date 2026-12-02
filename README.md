# 📊 Superstore Executive BI Dashboard

Interactive Business Intelligence dashboard built with **Streamlit** and **Plotly**, analysing 4 years of retail sales (2014–2017).

🔗 **Live app:** https://superstore-bi-dashboard-fqzojdwn2b9rgqchuhkty6.streamlit.app/

![Dashboard screenshot](screenshot.png)

## What it does
- **4 sidebar filters** (Year, Region, Category, Segment) with empty-state handling
- **5 KPI cards** (Sales, Profit, Margin, Orders, Avg Ship Days) with change vs the previous year
- **3 interactive Plotly charts:**
  - Trend: monthly sales (bars) + profit margin % (line)
  - Comparison: sales by sub-category, coloured by margin %
  - Relationship: average discount vs profit margin (bubble size = sales)
- **Automated insights** that change with the filters
- **Drill-down table** and **CSV download** of the filtered data

## OLAP operations used
| Operation | Where |
|---|---|
| Slice / Dice | Sidebar filters |
| Roll-up | Daily rows aggregated to months and sub-categories |
| Drill-down | "View filtered rows" table |

## Data
Superstore sales dataset (Kaggle). The raw file was dirty, so `clean_data.py` produces `data/superstore_clean.csv`:
- removed 388 duplicate rows
- unified typos (`Offcie Supplies`, `Furnitures`, `Tech`) and letter case in Category / Segment
- converted Sales from text (`$10.27`) to numbers and replaced fake placeholders (999999)
- fixed negative quantities, filled missing Sales from the product's unit price, dropped rows with missing Profit
- result: 10,382 → 9,484 rows, 0 missing values

## Run locally
```bash
pip install -r requirements.txt
python clean_data.py        # optional: rebuilds the clean CSV
streamlit run app.py
```

## Project structure
```
app.py                  main dashboard
clean_data.py           data cleaning script
requirements.txt        dependencies
.streamlit/config.toml  dark theme
data/superstore_clean.csv
data/raw/superstore-dataset.csv
```

## Business recommendations
1. **Cap discounts at 30%.** Orders with a discount of 30% or more are 14% of all orders but lost **$127,944** in total, a margin of about −37%, while the other orders earn about +22%. Total profit across the dataset is $271,102.
2. **Fix or reprice Tables and Bookcases.** Tables lose money overall (−8.8% margin, −$17,715) and Bookcases too (−3.8%). Tables sold with big discounts lost $30,270, while Tables sold without them made $12,555. Furniture overall earns only a 2.2% margin versus about 17% for Office Supplies and Technology.
3. **Investigate the Central region.** It has the lowest margin (8.6%) compared with West (14.2%) and East (13.9%). Review its discount policy and product mix first.

*Sales grew +19.5% in 2017 but margin slipped 1.0 point, so growth is currently being bought with discounts.*
