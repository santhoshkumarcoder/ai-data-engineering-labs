"""Generate the synthetic online store dataset as CSV files.

The seed is fixed, so everyone gets the same data. The CSVs are committed;
run this only if you want to change the dataset.
"""

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
START, END = date(2025, 1, 1), date(2026, 11, 30)
CUSTOMERS, ORDERS = 400, 3000

FIRST = "Aisha Omar Priya Rahul Maria Lucas Emma Noah Fatima Yusuf Chen Mei Sofia Daniel Grace Samuel Leila Karim Anna Tom".split()
LAST = "Khan Patel Silva Garcia Smith Brown Haddad Nasser Wang Tan Rossi Muller Mensah Reddy Kumar Jones Ali Costa Novak Dubois".split()
CITIES = [
    ("Dubai", "United Arab Emirates", 26), ("Abu Dhabi", "United Arab Emirates", 14),
    ("Sharjah", "United Arab Emirates", 8), ("Riyadh", "Saudi Arabia", 14),
    ("Jeddah", "Saudi Arabia", 9), ("Doha", "Qatar", 8), ("Kuwait City", "Kuwait", 7),
    ("Muscat", "Oman", 6), ("Manama", "Bahrain", 4), ("Amman", "Jordan", 4),
]
# name, category, list price, unit cost, popularity
PRODUCTS = [
    ("Wireless Earbuds", "Electronics", 59.00, 31.00, 10), ("Smart Watch", "Electronics", 149.00, 92.00, 6),
    ("Bluetooth Speaker", "Electronics", 45.00, 24.50, 7), ("Power Bank 20000mAh", "Electronics", 35.00, 17.00, 8),
    ("Webcam HD", "Electronics", 52.00, 29.00, 3), ("USB-C Hub", "Electronics", 39.00, 18.00, 5),
    ("Espresso Machine", "Home and Kitchen", 229.00, 151.00, 3), ("Air Fryer", "Home and Kitchen", 119.00, 74.00, 6),
    ("Knife Set", "Home and Kitchen", 65.00, 33.00, 3), ("Ceramic Dinner Set", "Home and Kitchen", 89.00, 51.00, 2),
    ("Desk Lamp", "Home and Kitchen", 32.00, 14.00, 5), ("Yoga Mat", "Sports", 28.00, 11.00, 7),
    ("Adjustable Dumbbells", "Sports", 189.00, 128.00, 2), ("Running Belt", "Sports", 18.00, 6.50, 4),
    ("Insulated Water Bottle", "Sports", 24.00, 9.00, 9), ("Resistance Bands", "Sports", 21.00, 7.00, 5),
    ("Travel Backpack", "Fashion", 79.00, 41.00, 5), ("Leather Wallet", "Fashion", 42.00, 19.00, 4),
    ("Sunglasses", "Fashion", 55.00, 21.00, 5), ("Cotton Hoodie", "Fashion", 48.00, 22.00, 6),
    ("Face Serum", "Beauty", 34.00, 11.00, 6), ("Hair Dryer", "Beauty", 69.00, 38.00, 3),
    ("Perfume Gift Set", "Beauty", 95.00, 47.00, 4), ("Sunscreen SPF50", "Beauty", 19.00, 7.00, 8),
]
REASONS = [("damaged", 25), ("wrong item", 15), ("not as described", 20), ("changed mind", 28), ("arrived late", 12)]
RETURN_RATE = {"Electronics": 0.09, "Fashion": 0.13, "Home and Kitchen": 0.06, "Sports": 0.04, "Beauty": 0.03}


def weighted(rng, pairs):
    return rng.choices([p[0] for p in pairs], [p[1] for p in pairs])[0]


def order_date(rng):
    """Pick a day, favouring growth over time and the November sale season."""
    span = (END - START).days
    while True:
        day = START + timedelta(days=rng.randint(0, span))
        weight = 0.5 + 0.3 * (day - START).days / span + (0.2 if day.month == 11 else 0)
        if rng.random() < weight:
            return day


def write(name, header, rows):
    with open(DATA / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def main():
    rng = random.Random(42)
    DATA.mkdir(exist_ok=True)

    customers, signup = [], {}
    for cid in range(1, CUSTOMERS + 1):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        city, country, _ = rng.choices(CITIES, [c[2] for c in CITIES])[0]
        segment = weighted(rng, [("consumer", 70), ("small business", 20), ("corporate", 10)])
        signup[cid] = START - timedelta(days=180) + timedelta(days=rng.randint(0, 800))
        customers.append((cid, f"{first} {last}", f"{first}.{last}{cid}@example.com".lower(),
                          city, country, segment, signup[cid]))

    # Some customers buy far more often than others.
    loyalty = {cid: rng.paretovariate(1.6) for cid in signup}
    items, returns, orders = [], [], []
    for oid, day in enumerate(sorted(order_date(rng) for _ in range(ORDERS)), start=1):
        eligible = [c for c in signup if signup[c] <= day]
        cid = rng.choices(eligible, [min(loyalty[c], 12) for c in eligible])[0]
        at = datetime(day.year, day.month, day.day, rng.randint(7, 23), rng.randint(0, 59))
        if (END - day).days <= 4:
            status = weighted(rng, [("processing", 60), ("shipped", 35), ("cancelled", 5)])
        elif (END - day).days <= 10:
            status = weighted(rng, [("shipped", 60), ("delivered", 34), ("cancelled", 6)])
        else:
            status = weighted(rng, [("delivered", 93), ("cancelled", 7)])
        channel = weighted(rng, [("web", 48), ("mobile app", 34), ("marketplace", 18)])

        total = 0
        picks = rng.choices(range(len(PRODUCTS)), [p[4] for p in PRODUCTS], k=weighted(rng, [(1, 50), (2, 30), (3, 20)]))
        for line, idx in enumerate(dict.fromkeys(picks), start=1):
            _, category, price, _, _ = PRODUCTS[idx]
            charged = round(price * (0.95 if day.year == 2025 else 1), 2)
            qty = weighted(rng, [(1, 72), (2, 20), (3, 8)])
            discount = weighted(rng, [(0, 70), (10, 18), (20, 12)])
            if day.month == 11 and discount == 0 and rng.random() < 0.5:
                discount = 15
            amount = qty * charged * (1 - discount / 100)
            total += amount
            items.append((oid, line, idx + 1, qty, f"{charged:.2f}", discount))
            back = day + timedelta(days=rng.randint(5, 25))
            if status == "delivered" and back <= END and rng.random() < RETURN_RATE[category]:
                returned = rng.randint(1, qty)
                returns.append((len(returns) + 1, oid, line, back, returned, weighted(rng, REASONS),
                                f"{amount * returned / qty:.2f}"))
        orders.append((oid, cid, at, status, channel, "0.00" if total >= 100 else "7.50"))

    write("customers", ["customer_id", "full_name", "email", "city", "country", "segment", "signed_up_on"], customers)
    write("products", ["product_id", "product_name", "category", "list_price", "unit_cost"],
          [(i, n, c, f"{p:.2f}", f"{u:.2f}") for i, (n, c, p, u, _) in enumerate(PRODUCTS, start=1)])
    write("orders", ["order_id", "customer_id", "ordered_at", "status", "channel", "shipping_fee"], orders)
    write("order_items", ["order_id", "line_no", "product_id", "quantity", "unit_price", "discount_pct"], items)
    write("returns", ["return_id", "order_id", "line_no", "returned_on", "quantity", "reason", "refund_amount"], returns)


if __name__ == "__main__":
    main()
