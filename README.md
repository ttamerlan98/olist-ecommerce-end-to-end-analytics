# Olist E-Commerce End-to-End Analytics

End-to-end analysis of the public Brazilian E-Commerce dataset by Olist (**99,441 orders** across 8 relational tables, 2016–2018), built with **SQLite (SQL)**, **Python**, and **Excel**.

![Executive Dashboard](reports/executive_dashboard.png)

Downloadable 1-page PDF report: [`reports/executive_dashboard.pdf`](reports/executive_dashboard.pdf)  
Formula-driven Excel workbook: [`excel/olist_executive_dashboard.xlsx`](excel/olist_executive_dashboard.xlsx)

## Business Questions

1. How did GMV, delivered order volume, and average order value evolve across 2017–2018?
2. Which product categories and states drive the majority of revenue and freight load?
3. What is the real repeat-purchase and monthly cohort retention rate?
4. How strongly do delivery delays affect customer review scores?

## Key Findings

- **Scale:** `96,478` delivered orders (`97.02%` of `99,441` total) from `93,358` unique buyers generated **R$15.42M GMV** (`R$13.22M` items + `R$2.20M` freight; **14.3%** freight share) at **R$159.88 AOV**.
- **Late delivery kills review scores:** Early orders (`92.0%` of rated deliveries) average **4.29 / 5** with only **6.6%** 1-star reviews. Orders **4–7 days late** drop to **2.11 / 5** (`58.5%` 1-star), and orders **8+ days late** drop to **1.70 / 5** (`69.8%` 1-star).
- **Retention is very low:** Keyed properly on `customer_unique_id` (not per-order `customer_id`), **97.0%** (`90,557`) of unique buyers placed only one delivered order; only **3.0%** (`2,801`) returned. Monthly cohort retention (`M+1` to `M+6`) remains under **0.8%** across 2017–2018 cohorts (peak: `0.72%` for `2017-10` at `M+1`).
- **Regional disparity:** `SP` accounts for **37.4%** of GMV (`8.8` avg days, `4.5%` late rate), whereas `RJ` (`13.3%` GMV) averages `15.3` days with **12.1%** late deliveries. Among states with 500+ delivered orders, `MA` (`17.4%`), `CE` (`13.8%`), and `BA` (`12.2%`) show the highest late-delivery rates.
- **Seasonality & payments:** November 2017 peaked at **R$1.15M GMV** (`+53.7%` MoM), alongside a review dip to `3.99`. Credit cards account for **78.5%** of delivered payment value at **3.5** average installments; boleto accounts for **18.0%**.

## Data Quality Audit (from `sql/01_schema_and_cleaning.sql`)

| Check | Rows Affected | Handling |
| --- | ---: | --- |
| `orders_missing_approved_at` | 160 | Kept for status counts; excluded from delivered KPIs |
| `delivered_missing_customer_date` | 8 | Excluded from delivery-delay bucket analysis |
| `orders_without_items` | 775 | Excluded via `INNER JOIN` in `v_order_financials` |
| `orders_without_payments` | 1 | Left-joined in `v_order_financials` |
| `duplicate_review_order_ids` | 551 | Deduplicated by averaging `review_score` per `order_id` |
| `products_missing_category` | 610 | Labeled `'uncategorized'` via `COALESCE` |
| `payments_zero_or_negative` | 9 | Flagged in audit |

## Charts

| Monthly GMV & Orders | Delivery Delay vs Review Score |
| --- | --- |
| ![Monthly GMV and Orders](reports/charts/01_monthly_gmv_and_orders.png) | ![Delivery Delay vs Review](reports/charts/04_delivery_delay_vs_review.png) |

| Cohort Retention Heatmap | Top 10 Categories |
| --- | --- |
| ![Cohort Retention](reports/charts/02_cohort_retention_heatmap.png) | ![Top Categories](reports/charts/03_top_categories.png) |

## Repository Structure

```text
olist-ecommerce-end-to-end-analytics/
├── sql/
│   ├── 01_schema_and_cleaning.sql   # Audit checks + v_order_financials view
│   ├── 02_kpis_and_trends.sql       # Monthly GMV/AOV/MoM, categories, states
│   ├── 03_cohort_retention.sql      # customer_unique_id repeat + v_cohort_retention
│   └── 04_delivery_and_reviews.sql  # Delay buckets, payments, late states
├── python/
│   ├── build_database.py            # Loads 8 raw Olist CSVs into SQLite
│   ├── run_analysis.py              # Exports processed CSVs, renders PNG charts + PDF
│   └── eda_notebook.ipynb           # Pandas exploration companion notebook
├── data/
│   └── processed/                   # Small aggregated CSV outputs used by Excel/charts
├── excel/
│   └── olist_executive_dashboard.xlsx
├── reports/
│   ├── executive_dashboard.png
│   ├── executive_dashboard.pdf
│   └── charts/
├── .gitignore
└── README.md
```

Raw Olist CSVs (~64 MB) and `data/olist.db` are excluded via `.gitignore`.

## Limitations

- The dataset covers a marketplace with many third-party sellers and ends with partial data after August 2018; trend charts restrict to full active months (`2017-01` to `2018-08`).
- Cost of goods sold, seller commissions, and marketing spend are not present in Olist, so profitability and CAC/LTV margins cannot be calculated from this data alone.
- Review scores reflect only orders with submitted reviews and may carry response bias.

## Reproducing Locally

1. Download the 8 CSV files (all except `olist_geolocation_dataset.csv`) from the [Olist public dataset](https://github.com/olist/work-at-olist-data/tree/master/datasets) (or [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)) into `data/raw/`.
2. Build the SQLite database and execute the analytical layer:

```bash
python python/build_database.py
python python/run_analysis.py
```

## Practical Recommendations

1. **Prioritize delivery reliability in high-volume late states (`RJ`, `BA`, `CE`, `MA`):** Shifting orders from 4+ days late into on-time delivery addresses the primary driver of 1-star reviews.
2. **Tighten Black Friday / Q1 logistics buffers:** November 2017 (`3.99`) and Feb–Mar 2018 (`3.88`, `3.81`) saw noticeable review drops tied to peak load and delays.
3. **Invest in post-purchase retention selectively:** At `97.0%` one-time buyers, marketplace acquisition alone caps growth — test replenishment reminders in repeat-friendly categories such as `health_beauty` and `bed_bath_table`.

---

## Azərbaycanca qısa xülasə

Bu layihə rəsmi **Olist Brazilian E-Commerce** (`99,441` real sifariş, 8 əlaqəli cədvəl) üzərində **SQL + Python + Excel** birlikdə qurulmuş tam end-to-end analitika işidir.

- **SQL qatı (`sql/`):** məlumat keyfiyyəti yoxlaması, dublikat rəylərin təmizlənməsi, `v_order_financials` və `v_cohort_retention` view-ları (kohort `customer_id` yox, düzgün açar olan `customer_unique_id` üzrə qurulub).
- **Python qatı (`python/`):** SQLite bazasının yaradılması, emal olunmuş CSV-lər (`data/processed/`), 4 PNG qrafik və 1 səhifəlik rəhbərlik hesabatı (PNG ekran görüntüsü + PDF).
- **Excel qatı (`excel/`):** `Monthly_KPIs`, `Top_Categories`, `State_Performance`, `Delivery_vs_Reviews`, `Cohort_Retention` və formullu `Executive_Summary` səhifələrindən ibarət `.xlsx` faylı.

Əsas nəticələr: ümumi GMV **R$15.42M** (`96,478` çatdırılmış sifariş); 8+ gün gecikən sifarişlərdə 1 ulduz payı **69.8%** (erkən çatdırılmada cəmi **6.6%**); unikal alıcıların **97.0%**-i yalnız bir dəfə sifariş edib.
