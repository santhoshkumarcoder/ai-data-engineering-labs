"""Create the store schema, load the CSVs and set up a read-only role.

Usage: python load.py  (reads ADMIN_DATABASE_URL; the default matches docker-compose)
Running it again rebuilds the `store` schema from scratch. It touches nothing else.
"""

import csv
import os
from pathlib import Path

import psycopg
from psycopg import sql

HERE = Path(__file__).parent
TABLES = ["customers", "products", "orders", "order_items", "returns"]  # parents first
DEFAULT_URL = "postgresql://postgres:postgres@localhost:5432/store"

# The reader can see everything except customer email addresses.
READER_SETUP = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'store_reader') THEN
        CREATE ROLE store_reader LOGIN PASSWORD 'store_reader' NOSUPERUSER NOCREATEDB NOCREATEROLE;
    END IF;
END $$;
ALTER ROLE store_reader SET default_transaction_read_only = on;
ALTER ROLE store_reader SET search_path = store;
GRANT USAGE ON SCHEMA store TO store_reader;
GRANT SELECT ON products, orders, order_items, returns TO store_reader;
GRANT SELECT (customer_id, full_name, city, country, segment, signed_up_on) ON customers TO store_reader;
"""


def main():
    with psycopg.connect(os.environ.get("ADMIN_DATABASE_URL", DEFAULT_URL)) as conn:
        conn.execute((HERE / "schema.sql").read_text())
        for table in TABLES:
            path = HERE / "data" / f"{table}.csv"
            with open(path, newline="", encoding="utf-8") as f:
                columns = next(csv.reader(f))
            copy = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT csv, HEADER)").format(
                sql.Identifier("store", table), sql.SQL(", ").join(map(sql.Identifier, columns)))
            with conn.cursor() as cur:
                with cur.copy(copy) as stream:
                    stream.write(path.read_bytes())
                print(f"{table}: {cur.rowcount} rows")
        conn.execute(READER_SETUP)
        conn.execute("ANALYZE")


if __name__ == "__main__":
    main()
