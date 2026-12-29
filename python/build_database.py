import csv
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "olist.db"

TABLES = [
    (
        "customers",
        "olist_customers_dataset.csv",
        ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"],
        """CREATE TABLE customers (
            customer_id TEXT PRIMARY KEY,
            customer_unique_id TEXT NOT NULL,
            customer_zip_code_prefix TEXT,
            customer_city TEXT,
            customer_state TEXT
        )""",
    ),
    (
        "orders",
        "olist_orders_dataset.csv",
        [
            "order_id", "customer_id", "order_status", "order_purchase_timestamp",
            "order_approved_at", "order_delivered_carrier_date",
            "order_delivered_customer_date", "order_estimated_delivery_date",
        ],
        """CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            order_status TEXT NOT NULL,
            order_purchase_timestamp TEXT,
            order_approved_at TEXT,
            order_delivered_carrier_date TEXT,
            order_delivered_customer_date TEXT,
            order_estimated_delivery_date TEXT
        )""",
    ),
    (
        "order_items",
        "olist_order_items_dataset.csv",
        ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"],
        """CREATE TABLE order_items (
            order_id TEXT NOT NULL,
            order_item_id INTEGER NOT NULL,
            product_id TEXT NOT NULL,
            seller_id TEXT NOT NULL,
            shipping_limit_date TEXT,
            price REAL,
            freight_value REAL,
            PRIMARY KEY (order_id, order_item_id)
        )""",
    ),
    (
        "order_payments",
        "olist_order_payments_dataset.csv",
        ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
        """CREATE TABLE order_payments (
            order_id TEXT NOT NULL,
            payment_sequential INTEGER NOT NULL,
            payment_type TEXT,
            payment_installments INTEGER,
            payment_value REAL
        )""",
    ),
    (
        "order_reviews",
        "olist_order_reviews_dataset.csv",
        [
            "review_id", "order_id", "review_score", "review_comment_title",
            "review_comment_message", "review_creation_date", "review_answer_timestamp",
        ],
        """CREATE TABLE order_reviews (
            review_id TEXT,
            order_id TEXT NOT NULL,
            review_score INTEGER,
            review_comment_title TEXT,
            review_comment_message TEXT,
            review_creation_date TEXT,
            review_answer_timestamp TEXT
        )""",
    ),
    (
        "products",
        "olist_products_dataset.csv",
        [
            "product_id", "product_category_name", "product_name_lenght",
            "product_description_lenght", "product_photos_qty", "product_weight_g",
            "product_length_cm", "product_height_cm", "product_width_cm",
        ],
        """CREATE TABLE products (
            product_id TEXT PRIMARY KEY,
            product_category_name TEXT,
            product_name_length INTEGER,
            product_description_length INTEGER,
            product_photos_qty INTEGER,
            product_weight_g REAL,
            product_length_cm REAL,
            product_height_cm REAL,
            product_width_cm REAL
        )""",
    ),
    (
        "sellers",
        "olist_sellers_dataset.csv",
        ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"],
        """CREATE TABLE sellers (
            seller_id TEXT PRIMARY KEY,
            seller_zip_code_prefix TEXT,
            seller_city TEXT,
            seller_state TEXT
        )""",
    ),
    (
        "category_translation",
        "product_category_name_translation.csv",
        ["product_category_name", "product_category_name_english"],
        """CREATE TABLE category_translation (
            product_category_name TEXT PRIMARY KEY,
            product_category_name_english TEXT
        )""",
    ),
]


def to_num(val, kind):
    if val is None or val == "":
        return None
    try:
        return int(float(val)) if kind == "int" else float(val)
    except ValueError:
        return None


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = OFF;")
    conn.execute("PRAGMA synchronous = OFF;")

    for table_name, filename, csv_cols, ddl in TABLES:
        csv_path = RAW_DIR / filename
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing {csv_path}. Download Olist CSVs into data/raw/ first.")

        conn.execute(ddl)
        placeholders = ", ".join("?" for _ in csv_cols)
        if table_name == "products":
            insert_cols = [
                "product_id", "product_category_name", "product_name_length",
                "product_description_length", "product_photos_qty", "product_weight_g",
                "product_length_cm", "product_height_cm", "product_width_cm",
            ]
        else:
            insert_cols = csv_cols

        insert_sql = f"INSERT INTO {table_name} ({', '.join(insert_cols)}) VALUES ({placeholders})"

        batch = []
        count = 0
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                vals = []
                for c in csv_cols:
                    raw = row.get(c)
                    v = None if raw is None or raw.strip() == "" else raw.strip()
                    if table_name == "order_items" and c == "order_item_id":
                        v = to_num(v, "int")
                    elif table_name == "order_items" and c in ("price", "freight_value"):
                        v = to_num(v, "float")
                    elif table_name == "order_payments" and c in ("payment_sequential", "payment_installments"):
                        v = to_num(v, "int")
                    elif table_name == "order_payments" and c == "payment_value":
                        v = to_num(v, "float")
                    elif table_name == "order_reviews" and c == "review_score":
                        v = to_num(v, "int")
                    elif table_name == "products" and c in ("product_name_lenght", "product_description_lenght", "product_photos_qty"):
                        v = to_num(v, "int")
                    elif table_name == "products" and c in ("product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"):
                        v = to_num(v, "float")
                    vals.append(v)
                batch.append(vals)
                if len(batch) >= 10000:
                    conn.executemany(insert_sql, batch)
                    count += len(batch)
                    batch.clear()
        if batch:
            conn.executemany(insert_sql, batch)
            count += len(batch)
        print(f"Loaded {table_name:<22}: {count:>7,} rows")

    # Helpful indexes for joins and cohort queries
    indexes = [
        "CREATE INDEX idx_orders_customer ON orders(customer_id)",
        "CREATE INDEX idx_orders_status_date ON orders(order_status, order_purchase_timestamp)",
        "CREATE INDEX idx_customers_unique ON customers(customer_unique_id)",
        "CREATE INDEX idx_items_order ON order_items(order_id)",
        "CREATE INDEX idx_items_product ON order_items(product_id)",
        "CREATE INDEX idx_payments_order ON order_payments(order_id)",
        "CREATE INDEX idx_reviews_order ON order_reviews(order_id)",
    ]
    for ddl in indexes:
        conn.execute(ddl)

    conn.commit()
    conn.close()
    print(f"Database saved to {DB_PATH} ({DB_PATH.stat().st_size / (1024 * 1024):.1f} MB)")


if __name__ == "__main__":
    main()
