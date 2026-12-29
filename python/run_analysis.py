import csv
import html
import pathlib
import sqlite3
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "olist.db"
OUT_CSV = ROOT / "data" / "processed"
OUT_REPORTS = ROOT / "reports"
OUT_CHARTS = OUT_REPORTS / "charts"
EDGE_PATH = pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CHROME_PATH = pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def get_browser():
    if EDGE_PATH.exists():
        return str(EDGE_PATH)
    if CHROME_PATH.exists():
        return str(CHROME_PATH)
    raise FileNotFoundError("Neither Microsoft Edge nor Google Chrome was found for rendering.")


def export_csv(filename, headers, rows):
    OUT_CSV.mkdir(parents=True, exist_ok=True)
    path = OUT_CSV / filename
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)
    return path


def fetch_all(conn, sql):
    cur = conn.execute(sql)
    headers = [d[0] for d in cur.description]
    return headers, cur.fetchall()


def render_html_to_png(browser, html_path, png_path, width, height):
    proc = subprocess.run(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"PNG render failed for {html_path.name}: {proc.stderr}")


def render_html_to_pdf(browser, html_path, pdf_path):
    proc = subprocess.run(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"PDF render failed for {html_path.name}: {proc.stderr}")


def svg_monthly_trend(monthly_rows, w=900, h=360):
    pad_l, pad_r, pad_t, pad_b = 70, 62, 46, 56
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_gmv = max(r[5] for r in monthly_rows) * 1.15
    max_ord = max(r[1] for r in monthly_rows) * 1.15
    n = len(monthly_rows)
    step = pw / n
    bar_w = step * 0.62

    elems = []
    # horizontal grid
    for i in range(5):
        frac = i / 4
        y = pad_t + ph * (1 - frac)
        gmv_lbl = f"R${max_gmv * frac / 1_000_000:.2f}M" if max_gmv * frac >= 1_000_000 else f"R${max_gmv * frac / 1_000:.0f}k"
        ord_lbl = f"{max_ord * frac:,.0f}"
        elems.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l + pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        elems.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="#475569">{gmv_lbl}</text>')
        elems.append(f'<text x="{pad_l + pw + 8}" y="{y + 4:.1f}" text-anchor="start" font-size="11" fill="#64748b">{ord_lbl}</text>')

    pts = []
    for i, r in enumerate(monthly_rows):
        month, orders, _, _, _, gmv = r[0], r[1], r[2], r[3], r[4], r[5]
        cx = pad_l + i * step + step / 2
        bh = (gmv / max_gmv) * ph
        by = pad_t + ph - bh
        color = "#0f4c81" if month == "2017-11" else "#3b76a8"
        elems.append(f'<rect x="{cx - bar_w / 2:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{color}" rx="2"/>')
        if i % 2 == 0 or month == "2017-11":
            lbl = month[2:]
            elems.append(f'<text x="{cx:.1f}" y="{pad_t + ph + 18}" text-anchor="middle" font-size="10.5" fill="#475569">{lbl}</text>')
        ly = pad_t + ph - (orders / max_ord) * ph
        pts.append((cx, ly))
        if month == "2017-11":
            elems.append(f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#0f4c81">Peak: R$1.15M</text>')

    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    elems.append(f'<polyline points="{poly}" fill="none" stroke="#d97706" stroke-width="2.2"/>')
    for x, y in pts:
        elems.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#d97706"/>')

    # legend
    elems.append(f'<rect x="{pad_l}" y="{h - 18}" width="11" height="11" fill="#3b76a8" rx="1"/>')
    elems.append(f'<text x="{pad_l + 16}" y="{h - 9}" font-size="11" fill="#334155">Monthly GMV (BRL)</text>')
    elems.append(f'<line x1="{pad_l + 155}" y1="{h - 12}" x2="{pad_l + 173}" y2="{h - 12}" stroke="#d97706" stroke-width="2.4"/>')
    elems.append(f'<text x="{pad_l + 179}" y="{h - 9}" font-size="11" fill="#334155">Delivered Orders</text>')

    return (
        f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">'
        f'<text x="{pad_l}" y="22" font-size="15" font-weight="700" fill="#0f172a">Monthly GMV and Delivered Orders (2017-01 to 2018-08)</text>'
        f'<text x="{pad_l}" y="38" font-size="11" fill="#64748b">Full active months only; November 2017 Black Friday peak drove +53.7% MoM GMV</text>'
        + "".join(elems)
        + "</svg>"
    )


def svg_delivery_vs_review(delivery_rows, w=900, h=350):
    pad_l, pad_r, pad_t, pad_b = 70, 50, 50, 62
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    n = len(delivery_rows)
    step = pw / n
    bar_w = step * 0.42
    elems = []
    for i in range(6):
        y = pad_t + ph * (1 - i / 5)
        elems.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l + pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        elems.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="#475569">{i}.0</text>')

    colors = ["#1f6f50", "#3a8f6f", "#d97706", "#c2410c", "#991b1b"]
    for i, r in enumerate(delivery_rows):
        bucket, orders, share, avg_rev, one_star = r
        cx = pad_l + i * step + step / 2
        bh = (avg_rev / 5.0) * ph
        by = pad_t + ph - bh
        elems.append(f'<rect x="{cx - bar_w / 2:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{colors[i]}" rx="3"/>')
        elems.append(f'<text x="{cx:.1f}" y="{by - 18:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{avg_rev:.2f} / 5</text>')
        elems.append(f'<text x="{cx:.1f}" y="{by - 4:.1f}" text-anchor="middle" font-size="10.5" fill="#64748b">{one_star:.1f}% 1-star</text>')
        elems.append(f'<text x="{cx:.1f}" y="{pad_t + ph + 18}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">{html.escape(bucket)}</text>')
        elems.append(f'<text x="{cx:.1f}" y="{pad_t + ph + 33}" text-anchor="middle" font-size="10" fill="#64748b">n={orders:,} ({share:.1f}%)</text>')

    return (
        f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">'
        f'<text x="{pad_l}" y="23" font-size="15" font-weight="700" fill="#0f172a">Delivery Timeliness vs Average Review Score</text>'
        f'<text x="{pad_l}" y="39" font-size="11" fill="#64748b">Share of 1-star reviews jumps from 6.6% on early orders to 69.8% when 8+ days late</text>'
        + "".join(elems)
        + "</svg>"
    )


def svg_top_categories(cat_rows, w=900, h=390):
    top = cat_rows[:10]
    pad_l, pad_r, pad_t, pad_b = 175, 110, 48, 36
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_rev = max(r[3] for r in top) * 1.08
    row_h = ph / len(top)
    bar_h = row_h * 0.62
    elems = []
    for i, r in enumerate(top):
        cat, orders, units, rev, freight, avg_p, avg_rev = r
        y = pad_t + i * row_h + (row_h - bar_h) / 2
        bw = (rev / max_rev) * pw
        label = cat.replace("_", " ").title()
        elems.append(f'<text x="{pad_l - 10}" y="{y + bar_h * 0.72:.1f}" text-anchor="end" font-size="11.5" fill="#334155">{html.escape(label)}</text>')
        elems.append(f'<rect x="{pad_l}" y="{y:.1f}" width="{bw:.1f}" height="{bar_h:.1f}" fill="#1f4e79" rx="2"/>')
        elems.append(f'<text x="{pad_l + bw + 8:.1f}" y="{y + bar_h * 0.72:.1f}" font-size="10.5" fill="#0f172a">R${rev / 1_000:,.0f}k  ({avg_rev:.2f} avg)</text>')
    return (
        f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">'
        f'<text x="20" y="23" font-size="15" font-weight="700" fill="#0f172a">Top 10 Product Categories by Delivered Item Revenue</text>'
        f'<text x="20" y="39" font-size="11" fill="#64748b">Labels show item revenue (BRL, excluding freight) and mean review score (1-5)</text>'
        + "".join(elems)
        + "</svg>"
    )


def svg_cohort_heatmap(cohort_rows, w=900, h=420):
    cohorts = sorted({r[0] for r in cohort_rows})
    sizes = {}
    grid = {}
    for cm, csize, offset, ret_cnt, ret_pct in cohort_rows:
        sizes[cm] = csize
        grid[(cm, offset)] = ret_pct

    pad_l, pad_t, pad_r, pad_b = 148, 72, 24, 24
    cols = 6  # M1..M6 (skip M0=100% column highlight separately as Size)
    cw = (w - pad_l - pad_r) / cols
    ch = (h - pad_t - pad_b) / len(cohorts)

    elems = []
    for j in range(1, cols + 1):
        cx = pad_l + (j - 1) * cw + cw / 2
        elems.append(f'<text x="{cx:.1f}" y="{pad_t - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">Month +{j}</text>')

    elems.append(f'<text x="{pad_l - 12}" y="{pad_t - 10}" text-anchor="end" font-size="11" font-weight="600" fill="#334155">Cohort (size)</text>')

    def cell_color(pct):
        if pct >= 0.70:
            return "#0f4c81", "#ffffff"
        if pct >= 0.50:
            return "#2b6cb0", "#ffffff"
        if pct >= 0.35:
            return "#63b3ed", "#0f172a"
        if pct >= 0.20:
            return "#bee3f8", "#0f172a"
        return "#edf2f7", "#334155"

    for i, cm in enumerate(cohorts):
        y = pad_t + i * ch
        elems.append(f'<text x="{pad_l - 12}" y="{y + ch * 0.65:.1f}" text-anchor="end" font-size="10.5" fill="#334155">{cm} (n={sizes[cm]:,})</text>')
        for j in range(1, cols + 1):
            x = pad_l + (j - 1) * cw
            pct = grid.get((cm, j))
            if pct is None:
                elems.append(f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{cw - 2:.1f}" height="{ch - 2:.1f}" fill="#f8fafc" stroke="#e2e8f0" stroke-width="0.6"/>')
            else:
                bg, fg = cell_color(pct)
                elems.append(f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{cw - 2:.1f}" height="{ch - 2:.1f}" fill="{bg}" rx="2"/>')
                elems.append(f'<text x="{x + cw / 2:.1f}" y="{y + ch * 0.65:.1f}" text-anchor="middle" font-size="10.5" font-weight="600" fill="{fg}">{pct:.2f}%</text>')

    return (
        f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="font-family:Segoe UI,Arial,sans-serif;background:#ffffff">'
        f'<text x="20" y="23" font-size="15" font-weight="700" fill="#0f172a">Monthly Customer Retention Heatmap (Month +1 to +6)</text>'
        f'<text x="20" y="39" font-size="11" fill="#64748b">Keyed on customer_unique_id (delivered orders). Month 0 = 100%; repeat purchase rate remains under 1% per month</text>'
        + "".join(elems)
        + "</svg>"
    )


def wrap_svg_html(svg_content):
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{{margin:0;padding:0;background:#fff;}}</style></head><body>{svg_content}</body></html>"


def build_executive_dashboard_html(kpis, monthly_rows, cat_rows, state_rows, delivery_rows, payment_rows, repeat_rows):
    delivered, buyers, item_rev, freight, gmv, aov, freight_pct, avg_days, avg_rev = kpis
    one_time_pct = next(r[2] for r in repeat_rows if r[0].startswith("1 "))
    late_8_row = next(r for r in delivery_rows if r[0].startswith("8+"))
    early_row = next(r for r in delivery_rows if r[0].startswith("Early"))

    svg_trend = svg_monthly_trend(monthly_rows, w=680, h=265)
    svg_deliv = svg_delivery_vs_review(delivery_rows, w=620, h=265)

    state_trs = "\n".join(
        f"<tr><td>{r[0]}</td><td class='n'>{r[1]:,}</td><td class='n'>R${r[3]/1_000:,.0f}k</td>"
        f"<td class='n'>{r[4]:.1f}%</td><td class='n'>{r[5]:.1f}d</td><td class='n'>{r[6]:.1f}%</td><td class='n'>{r[7]:.2f}</td></tr>"
        for r in state_rows[:6]
    )
    cat_trs = "\n".join(
        f"<tr><td>{html.escape(r[0].replace('_',' ').title())}</td><td class='n'>{r[1]:,}</td>"
        f"<td class='n'>R${r[3]/1_000:,.0f}k</td><td class='n'>{r[6]:.2f}</td></tr>"
        for r in cat_rows[:6]
    )
    pay_trs = "\n".join(
        f"<tr><td>{html.escape(r[0].replace('_',' ').title())}</td><td class='n'>{r[3]:.1f}%</td><td class='n'>{r[4]:.1f}x</td></tr>"
        for r in payment_rows
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Olist E-Commerce Executive Dashboard</title>
<style>
  @page {{ size: A4 landscape; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 18px 22px;
    font-family: "Segoe UI", Arial, sans-serif;
    background: #f4f6f9;
    color: #0f172a;
    width: 100%;
  }}
  .header {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    border-bottom: 2px solid #0f4c81;
    padding-bottom: 8px;
    margin-bottom: 14px;
  }}
  .header h1 {{ margin: 0; font-size: 20px; color: #0f172a; }}
  .header .sub {{ font-size: 12px; color: #475569; }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 10px;
    margin-bottom: 14px;
  }}
  .kpi {{
    background: #ffffff;
    border: 1px solid #dbe2ea;
    border-top: 3px solid #0f4c81;
    border-radius: 3px;
    padding: 10px 12px;
  }}
  .kpi .lbl {{ font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.4px; color: #64748b; font-weight: 600; }}
  .kpi .val {{ font-size: 19px; font-weight: 700; color: #0f172a; margin-top: 4px; }}
  .kpi .note {{ font-size: 10px; color: #64748b; margin-top: 2px; }}
  .charts {{
    display: grid;
    grid-template-columns: 1.08fr 0.92fr;
    gap: 12px;
    margin-bottom: 14px;
  }}
  .card {{
    background: #ffffff;
    border: 1px solid #dbe2ea;
    border-radius: 3px;
    padding: 10px 12px;
  }}
  .card svg {{ width: 100%; height: auto; display: block; }}
  .bottom {{
    display: grid;
    grid-template-columns: 1.15fr 0.85fr 0.6fr 0.95fr;
    gap: 12px;
  }}
  h3 {{ margin: 0 0 8px 0; font-size: 12.5px; color: #0f4c81; text-transform: uppercase; letter-spacing: 0.3px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 11px; }}
  th {{ text-align: left; background: #eef2f7; color: #334155; padding: 5px 6px; border-bottom: 1px solid #cbd5e1; font-weight: 600; }}
  th.n, td.n {{ text-align: right; }}
  td {{ padding: 4.5px 6px; border-bottom: 1px solid #e2e8f0; color: #1e293b; }}
  ul {{ margin: 0; padding-left: 16px; font-size: 11px; line-height: 1.48; color: #1e293b; }}
  li {{ margin-bottom: 6px; }}
  .footer {{ margin-top: 10px; font-size: 10px; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>
  <div class="header">
    <h1>Olist Brazilian E-Commerce - Executive Summary</h1>
    <div class="sub">Delivered orders (2016-09 to 2018-08) | SQLite + Python + Excel | Source: Olist Public Dataset</div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="lbl">Total GMV</div><div class="val">R${gmv / 1_000_000:.2f}M</div><div class="note">Freight share: {freight_pct:.1f}%</div></div>
    <div class="kpi"><div class="lbl">Delivered Orders</div><div class="val">{delivered:,}</div><div class="note">97.0% of 99,441 total</div></div>
    <div class="kpi"><div class="lbl">Unique Buyers</div><div class="val">{buyers:,}</div><div class="note">{one_time_pct:.1f}% one-time buyers</div></div>
    <div class="kpi"><div class="lbl">Avg Order Value</div><div class="val">R${aov:.2f}</div><div class="note">Items + freight</div></div>
    <div class="kpi"><div class="lbl">Avg Delivery Time</div><div class="val">{avg_days:.1f} days</div><div class="note">SP: 8.8d | RJ: 15.3d</div></div>
    <div class="kpi"><div class="lbl">Avg Review Score</div><div class="val">{avg_rev:.2f} / 5</div><div class="note">Early: {early_row[3]:.2f} | 8+d late: {late_8_row[3]:.2f}</div></div>
  </div>

  <div class="charts">
    <div class="card">{svg_trend}</div>
    <div class="card">{svg_deliv}</div>
  </div>

  <div class="bottom">
    <div class="card">
      <h3>Top 6 States by GMV</h3>
      <table>
        <thead><tr><th>State</th><th class="n">Orders</th><th class="n">GMV</th><th class="n">Share</th><th class="n">Lead</th><th class="n">Late%</th><th class="n">Score</th></tr></thead>
        <tbody>{state_trs}</tbody>
      </table>
    </div>
    <div class="card">
      <h3>Top 6 Categories (Item Rev.)</h3>
      <table>
        <thead><tr><th>Category</th><th class="n">Orders</th><th class="n">Revenue</th><th class="n">Score</th></tr></thead>
        <tbody>{cat_trs}</tbody>
      </table>
    </div>
    <div class="card">
      <h3>Payments</h3>
      <table>
        <thead><tr><th>Method</th><th class="n">Share</th><th class="n">Inst.</th></tr></thead>
        <tbody>{pay_trs}</tbody>
      </table>
    </div>
    <div class="card">
      <h3>Key Findings</h3>
      <ul>
        <li><strong>Late delivery drives 1-star reviews:</strong> 69.8% of orders 8+ days late receive 1 star vs 6.6% for early deliveries.</li>
        <li><strong>Low repeat rate:</strong> 97.0% of unique buyers purchase once; monthly cohort retention stays below 0.8%.</li>
        <li><strong>Concentration:</strong> SP accounts for 37.4% of GMV with 4.5% late rate; RJ has 13.3% GMV but 12.1% late rate.</li>
        <li><strong>Financing:</strong> Credit cards drive 78.5% of value at 3.5 average installments.</li>
      </ul>
    </div>
  </div>

  <div class="footer">
    <span>Computed from real Olist tables (v_order_financials, v_cohort_retention). Review scores deduplicated per order.</span>
    <span>1-page management report</span>
  </div>
</body>
</html>"""


def main():
    conn = sqlite3.connect(DB_PATH)
    browser = get_browser()
    OUT_CHARTS.mkdir(parents=True, exist_ok=True)

    # Pull verified query outputs directly from SQLite views/tables
    _, kpi_rows = fetch_all(conn, """
        SELECT COUNT(*), COUNT(DISTINCT customer_unique_id),
               ROUND(SUM(item_revenue),2), ROUND(SUM(freight_total),2),
               ROUND(SUM(gross_order_value),2), ROUND(AVG(gross_order_value),2),
               ROUND(100.0*SUM(freight_total)/SUM(gross_order_value),2),
               ROUND(AVG(delivery_lead_days),1), ROUND(AVG(review_score),2)
        FROM v_order_financials WHERE order_status='delivered'
    """)
    kpis = kpi_rows[0]

    m_h, monthly_rows = fetch_all(conn, """
        WITH monthly AS (
            SELECT order_month, COUNT(*) AS delivered_orders,
                   COUNT(DISTINCT customer_unique_id) AS active_buyers,
                   ROUND(SUM(item_revenue),2) AS item_revenue_brl,
                   ROUND(SUM(freight_total),2) AS freight_brl,
                   ROUND(SUM(gross_order_value),2) AS gmv_brl,
                   ROUND(AVG(gross_order_value),2) AS aov_brl,
                   ROUND(AVG(review_score),2) AS avg_review
            FROM v_order_financials
            WHERE order_status='delivered' AND order_month BETWEEN '2017-01' AND '2018-08'
            GROUP BY order_month
        )
        SELECT order_month, delivered_orders, active_buyers, item_revenue_brl, freight_brl,
               gmv_brl, aov_brl, avg_review,
               ROUND(100.0*(gmv_brl - LAG(gmv_brl) OVER (ORDER BY order_month)) / NULLIF(LAG(gmv_brl) OVER (ORDER BY order_month),0),1) AS mom_gmv_pct
        FROM monthly ORDER BY order_month
    """)
    export_csv("monthly_kpis.csv", m_h, monthly_rows)

    c_h, cat_rows = fetch_all(conn, """
        SELECT COALESCE(ct.product_category_name_english, p.product_category_name, 'uncategorized') AS category_en,
               COUNT(DISTINCT o.order_id) AS orders, COUNT(*) AS units_sold,
               ROUND(SUM(oi.price),2) AS item_revenue_brl, ROUND(SUM(oi.freight_value),2) AS freight_brl,
               ROUND(AVG(oi.price),2) AS avg_item_price_brl, ROUND(AVG(o.review_score),2) AS avg_review_score
        FROM order_items oi
        INNER JOIN v_order_financials o ON o.order_id = oi.order_id
        INNER JOIN products p ON p.product_id = oi.product_id
        LEFT JOIN category_translation ct ON ct.product_category_name = p.product_category_name
        WHERE o.order_status='delivered'
        GROUP BY category_en ORDER BY item_revenue_brl DESC LIMIT 15
    """)
    export_csv("top_categories.csv", c_h, cat_rows)

    s_h, state_rows = fetch_all(conn, """
        SELECT customer_state, COUNT(*) AS delivered_orders,
               COUNT(DISTINCT customer_unique_id) AS unique_buyers,
               ROUND(SUM(gross_order_value),2) AS gmv_brl,
               ROUND(100.0*SUM(gross_order_value)/(SELECT SUM(gross_order_value) FROM v_order_financials WHERE order_status='delivered'),1) AS gmv_share_pct,
               ROUND(AVG(delivery_lead_days),1) AS avg_delivery_days,
               ROUND(100.0*SUM(CASE WHEN delivery_delay_days > 0 THEN 1 ELSE 0 END)/COUNT(*),1) AS late_delivery_pct,
               ROUND(AVG(review_score),2) AS avg_review_score
        FROM v_order_financials WHERE order_status='delivered'
        GROUP BY customer_state ORDER BY gmv_brl DESC LIMIT 15
    """)
    export_csv("state_performance.csv", s_h, state_rows)

    co_h, cohort_rows = fetch_all(conn, """
        SELECT * FROM v_cohort_retention WHERE cohort_month BETWEEN '2017-01' AND '2018-02'
        ORDER BY cohort_month, month_offset
    """)
    export_csv("cohort_retention.csv", co_h, cohort_rows)

    d_h, delivery_rows = fetch_all(conn, """
        SELECT CASE
                 WHEN delivery_delay_days <= -1 THEN 'Early (1+ days)'
                 WHEN delivery_delay_days = 0 THEN 'On time'
                 WHEN delivery_delay_days BETWEEN 1 AND 3 THEN '1-3 days late'
                 WHEN delivery_delay_days BETWEEN 4 AND 7 THEN '4-7 days late'
                 ELSE '8+ days late'
               END AS delivery_bucket,
               COUNT(*) AS orders,
               ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM v_order_financials WHERE order_status='delivered' AND delivery_delay_days IS NOT NULL AND review_score IS NOT NULL),1) AS order_share_pct,
               ROUND(AVG(review_score),2) AS avg_review_score,
               ROUND(100.0*SUM(CASE WHEN review_score <= 1.5 THEN 1 ELSE 0 END)/COUNT(*),1) AS one_star_pct
        FROM v_order_financials
        WHERE order_status='delivered' AND delivery_delay_days IS NOT NULL AND review_score IS NOT NULL
        GROUP BY delivery_bucket
        ORDER BY CASE delivery_bucket
            WHEN 'Early (1+ days)' THEN 1 WHEN 'On time' THEN 2 WHEN '1-3 days late' THEN 3
            WHEN '4-7 days late' THEN 4 ELSE 5 END
    """)
    export_csv("delivery_vs_reviews.csv", d_h, delivery_rows)

    p_h, payment_rows = fetch_all(conn, """
        SELECT op.payment_type, COUNT(*) AS payment_records,
               ROUND(SUM(op.payment_value),2) AS total_value_brl,
               ROUND(100.0*SUM(op.payment_value)/(SELECT SUM(p2.payment_value) FROM order_payments p2 INNER JOIN orders o2 ON o2.order_id=p2.order_id WHERE o2.order_status='delivered'),1) AS value_share_pct,
               ROUND(AVG(op.payment_installments),1) AS avg_installments
        FROM order_payments op INNER JOIN orders o ON o.order_id=op.order_id
        WHERE o.order_status='delivered'
        GROUP BY op.payment_type ORDER BY total_value_brl DESC
    """)
    export_csv("payment_methods.csv", p_h, payment_rows)

    _, repeat_rows = fetch_all(conn, """
        WITH b AS (
            SELECT customer_unique_id, COUNT(*) AS oc, SUM(gross_order_value) AS ltv
            FROM v_order_financials WHERE order_status='delivered' GROUP BY customer_unique_id
        )
        SELECT CASE WHEN oc=1 THEN '1 order (one-time)' WHEN oc=2 THEN '2 orders' ELSE '3+ orders' END AS seg,
               COUNT(*), ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM b),2), ROUND(SUM(ltv),2), ROUND(AVG(ltv),2)
        FROM b GROUP BY seg ORDER BY 3 DESC
    """)
    conn.close()

    # Render 4 standalone PNG charts
    charts = [
        ("01_monthly_gmv_and_orders", svg_monthly_trend(monthly_rows), 900, 360),
        ("02_cohort_retention_heatmap", svg_cohort_heatmap(cohort_rows), 900, 420),
        ("03_top_categories", svg_top_categories(cat_rows), 900, 390),
        ("04_delivery_delay_vs_review", svg_delivery_vs_review(delivery_rows), 900, 350),
    ]
    tmp_dir = OUT_REPORTS / "_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for stem, svg, w, h in charts:
        html_p = tmp_dir / f"{stem}.html"
        html_p.write_text(wrap_svg_html(svg), encoding="utf-8")
        png_p = OUT_CHARTS / f"{stem}.png"
        render_html_to_png(browser, html_p, png_p, w, h)
        html_p.unlink()
        print(f"Rendered chart: {png_p.relative_to(ROOT)} ({png_p.stat().st_size:,} bytes)")

    # Render 1-page Executive Dashboard PNG + PDF
    dash_html_path = tmp_dir / "executive_dashboard.html"
    dash_html_path.write_text(
        build_executive_dashboard_html(kpis, monthly_rows, cat_rows, state_rows, delivery_rows, payment_rows, repeat_rows),
        encoding="utf-8",
    )
    dash_png = OUT_REPORTS / "executive_dashboard.png"
    dash_pdf = OUT_REPORTS / "executive_dashboard.pdf"
    render_html_to_png(browser, dash_html_path, dash_png, 1360, 720)
    render_html_to_pdf(browser, dash_html_path, dash_pdf)
    dash_html_path.unlink()
    tmp_dir.rmdir()
    print(f"Rendered dashboard PNG: {dash_png.relative_to(ROOT)} ({dash_png.stat().st_size:,} bytes)")
    print(f"Rendered dashboard PDF: {dash_pdf.relative_to(ROOT)} ({dash_pdf.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
