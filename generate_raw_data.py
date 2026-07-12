"""
Generates raw, messy source files to simulate what a real ingestion pipeline
receives: inconsistent date formats, duplicate rows, nulls, whitespace/casing
issues, and orphaned foreign keys. This is the "before" state the pipeline
has to clean up.
"""
import csv
import random
from datetime import datetime, timedelta

random.seed(42)

OUT = "raw_data"

CITIES = ["Ludhiana", "Chandigarh", "Delhi", "Mumbai", "Bangalore", "Pune", "Jaipur", "Lucknow"]
PRODUCT_NAMES = [
    "Wireless Mouse", "USB-C Hub", "Mechanical Keyboard", "27in Monitor",
    "Laptop Stand", "Webcam HD", "Noise Cancelling Headphones", "Desk Lamp",
    "External SSD 1TB", "Bluetooth Speaker"
]
CATEGORIES = ["Electronics", "Accessories", "Peripherals"]

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d %b %Y"]


def rand_date(start, end):
    delta = end - start
    d = start + timedelta(days=random.randint(0, delta.days))
    fmt = random.choice(DATE_FORMATS)
    return d.strftime(fmt)


def gen_customers(n=120):
    rows = []
    for cid in range(1001, 1001 + n):
        name = f"Customer_{cid}"
        city = random.choice(CITIES)
        # inject casing / whitespace inconsistency
        if random.random() < 0.2:
            city = f"  {city.upper()}  "
        signup = rand_date(datetime(2023, 1, 1), datetime(2025, 12, 31))
        email = f"user{cid}@example.com" if random.random() > 0.05 else ""  # missing email
        rows.append([cid, name, city, signup, email])

    # inject exact duplicate rows (simulates upstream re-send)
    dupes = random.sample(rows, 6)
    rows.extend(dupes)
    random.shuffle(rows)
    return rows


def gen_products(n=len(PRODUCT_NAMES)):
    rows = []
    for i, name in enumerate(PRODUCT_NAMES, start=501):
        category = random.choice(CATEGORIES)
        price = round(random.uniform(299, 8999), 2)
        rows.append([i, name, category, price])
    return rows


def gen_orders(customer_ids, product_ids, n=2500):
    rows = []
    for oid in range(1, n + 1):
        cust = random.choice(customer_ids)
        # inject orphaned foreign key (customer that doesn't exist) ~1%
        if random.random() < 0.01:
            cust = cust + 99999
        prod = random.choice(product_ids)
        if random.random() < 0.01:
            prod = prod + 9999
        qty = random.choice([1, 1, 1, 2, 2, 3, 5])
        order_date = rand_date(datetime(2025, 1, 1), datetime(2025, 12, 31))
        status = random.choice(["completed", "completed", "completed", "cancelled", "refunded", "COMPLETED", " completed "])
        # inject nulls in quantity occasionally
        qty_val = qty if random.random() > 0.02 else ""
        rows.append([oid, cust, prod, order_date, qty_val, status])

    dupes = random.sample(rows, 15)
    rows.extend(dupes)
    random.shuffle(rows)
    return rows


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


if __name__ == "__main__":
    customers = gen_customers()
    products = gen_products()
    write_csv(f"{OUT}/customers_raw.csv", ["customer_id", "name", "city", "signup_date", "email"], customers)
    write_csv(f"{OUT}/products_raw.csv", ["product_id", "name", "category", "unit_price"], products)

    customer_ids = [c[0] for c in customers]
    product_ids = [p[0] for p in products]
    orders = gen_orders(customer_ids, product_ids)
    write_csv(f"{OUT}/orders_raw.csv", ["order_id", "customer_id", "product_id", "order_date", "quantity", "status"], orders)

    print(f"Generated {len(customers)} customer rows, {len(products)} product rows, {len(orders)} order rows.")
