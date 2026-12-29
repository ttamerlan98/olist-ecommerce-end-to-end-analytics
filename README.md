# Olist e-commerce analysis

I used the public Olist dataset to go from raw CSVs to SQLite, a few Python checks, and an Excel/PDF summary. The data covers 2016-2018 and 99,441 orders.

![Executive dashboard](reports/executive_dashboard.png)

PDF: [executive dashboard](reports/executive_dashboard.pdf)
Excel: [dashboard workbook](excel/olist_executive_dashboard.xlsx)

## Notes from the numbers

The delivered part of the dataset is 96,478 orders. I grouped customers by `customer_unique_id`, since `customer_id` is repeated across different orders.

One result I checked twice: 97.02% of those delivered orders came from buyers who appear only once. Monthly repeat purchase cohorts stay below 0.8% through M+6.

GMV is R$15.42M: R$13.22M for items and R$2.20M for freight. AOV is R$159.88. São Paulo has the largest share at 37.4%. Maranhão, Ceará, and Bahia are the slower states among those with at least 500 delivered orders.

Delivery delay also shows up in review scores. Early orders average 4.29/5, while orders late by 4-7 days average 2.11/5. The 8+ day bucket is lower at 1.70/5.

November 2017 reached R$1.15M GMV, 53.7% above October. I kept the monthly trend from January 2017 to August 2018 because later 2018 data is partial.

## Raw data checks

The cleaning decisions are in `sql/01_schema_and_cleaning.sql`. Before building reports, I checked:

- 160 orders have no `approved_at`; kept for status counts, not for delivered KPIs
- 8 delivered orders have no customer delivery date; not placed in delay buckets
- 775 orders have no items; removed from financial joins
- 1 order has no payment; joined with `LEFT JOIN`
- 551 order IDs have duplicate reviews; review scores are averaged
- 610 products have no category; placed in `uncategorized`
- 9 payments are zero or negative; flagged instead of silently removed

I also ran the same results in SQLite and Excel. This was partly to catch join mistakes, not just to make more outputs.

## Charts and reports

- [Monthly GMV and orders](reports/charts/01_monthly_gmv_and_orders.png)
- [Cohort retention heatmap](reports/charts/02_cohort_retention_heatmap.png)
- [Top categories](reports/charts/03_top_categories.png)
- [Delivery delay and review score](reports/charts/04_delivery_delay_vs_review.png)

The PDF and workbook are separate exports. The workbook may be easier for small filters; the PDF is the fixed overview.

## Run locally

The raw CSV files and `data/olist.db` are ignored because of their size. Download the 8 used Olist CSV files, excluding `olist_geolocation_dataset.csv`, into `data/raw/`, then run:

```bash
python python/build_database.py
python python/run_analysis.py
```

The source scripts are under `sql/` and `python/`. `python/eda_notebook.ipynb` is useful for checking an output quickly.

## Limits

Olist has no cost of goods, commission, marketing spend, or inventory cost. I did not turn the data into profit or CAC/LTV estimates.

Reviews are only available for orders whose buyer left a rating. Payment, delivery, and review fields also have their own missing or duplicate cases, so the numbers here describe the available records rather than every order in the source.
