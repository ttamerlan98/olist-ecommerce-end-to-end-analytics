# Olist E-Commerce Analytics

Analysis of the public Olist Brazilian e-commerce dataset (99,441 orders across 8 CSV tables, 2016-2018) using SQLite, Python, and Excel.

![Executive Dashboard](reports/executive_dashboard.png)

PDF: [`reports/executive_dashboard.pdf`](reports/executive_dashboard.pdf) | Excel: [`excel/olist_executive_dashboard.xlsx`](excel/olist_executive_dashboard.xlsx)

## What stood out

- 96,478 delivered orders (97.02%) from 93,358 unique buyers totaled R$15.42M GMV (R$13.22M items + R$2.20M freight, 14.3% freight share) and R$159.88 AOV.
- Early deliveries (92.0% of rated orders) average 4.29/5 with 6.6% 1-star reviews. Orders 4-7 days late drop to 2.11/5 (58.5% 1-star), and 8+ days late drop to 1.70/5 (69.8% 1-star).
- Grouping by `customer_unique_id` instead of `customer_id`, 97.0% (90,557) bought once and only 3.0% (2,801) came back. Monthly cohort retention from M+1 to M+6 stays under 0.8% (highest is 0.72% for 2017-10 at M+1).
- SP brings 37.4% of GMV (8.8 avg days, 4.5% late). RJ (13.3% GMV) averages 15.3 days with 12.1% late. For states with 500+ delivered orders, MA (17.4%), CE (13.8%), and BA (12.2%) are late most often.
- Nov 2017 peaked at R$1.15M GMV (+53.7% MoM) while avg review slipped to 3.99 (Feb-Mar 2018 dipped to 3.88 and 3.81). Credit cards cover 78.5% of payment value (3.5 avg installments), boleto covers 18.0%.

## Cleaning notes (`sql/01_schema_and_cleaning.sql`)

A few rough edges in the raw tables: 160 orders are missing `approved_at` (kept for status counts, excluded from delivered KPIs), 8 delivered orders are missing customer delivery date (dropped from delay buckets), 775 orders have no items (`INNER JOIN` removes them in `v_order_financials`), 1 order has no payment (left-joined), 551 `order_id`s have duplicate reviews (averaged), 610 products have no category (mapped to `'uncategorized'`), and 9 payments are zero or negative (flagged).

## Charts

- [`reports/charts/01_monthly_gmv_and_orders.png`](reports/charts/01_monthly_gmv_and_orders.png)
- [`reports/charts/02_cohort_retention_heatmap.png`](reports/charts/02_cohort_retention_heatmap.png)
- [`reports/charts/03_top_categories.png`](reports/charts/03_top_categories.png)
- [`reports/charts/04_delivery_delay_vs_review.png`](reports/charts/04_delivery_delay_vs_review.png)

## Reproducing

Raw CSVs (~64 MB) and `data/olist.db` are gitignored. Put the 8 CSVs (everything except `olist_geolocation_dataset.csv`) from the [Olist dataset](https://github.com/olist/work-at-olist-data/tree/master/datasets) or [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `data/raw/`, then run:

```bash
python python/build_database.py
python python/run_analysis.py
```

The aggregated outputs end up in `data/processed/` and feed the Excel workbook and charts. SQL scripts live in `sql/` (`01_schema_and_cleaning.sql` through `04_delivery_and_reviews.sql`). There is also `python/eda_notebook.ipynb` for quick poking around in Pandas.

## Caveats

Data after August 2018 is partial, so trend charts stick to `2017-01` through `2018-08`. There is no COGS, commission, or marketing spend in Olist, so I didn't try to estimate profit or CAC/LTV. Reviews only exist for orders where buyers bothered to rate them.
