import pytest

from ask_db.guard import UnsafeQuery, check

TABLES = {"orders", "customers", "order_items"}


@pytest.mark.parametrize("sql", [
    "SELECT count(*) FROM orders;",
    "SELECT * FROM store.orders",
    "WITH recent AS (SELECT * FROM orders) SELECT count(*) FROM recent",
    "SELECT 1 FROM orders UNION ALL SELECT 2 FROM customers",
    "SELECT to_char(ordered_at, 'YYYY-MM'), rank() OVER (ORDER BY count(*)) FROM orders GROUP BY 1",
    "SELECT d FROM generate_series(1, 3) AS d",
    "SELECT 'drop table orders' FROM orders",
])
def test_allows_reading(sql):
    assert not check(sql, TABLES).endswith(";")


@pytest.mark.parametrize("sql", [
    "",
    "not sql at all (",
    "DELETE FROM orders",
    "DROP TABLE orders",
    "UPDATE orders SET status = 'cancelled'",
    "SELECT 1; DROP TABLE orders",
    "WITH gone AS (DELETE FROM orders RETURNING *) SELECT * FROM gone",
    "SELECT * INTO copy FROM orders",
    "SELECT * FROM orders FOR UPDATE",
    "COPY orders TO '/tmp/x'",
    "SET default_transaction_read_only = off",
    "SELECT * FROM pg_catalog.pg_user",
    "SELECT * FROM pg_shadow",
    "WITH pg_shadow AS (SELECT 1) SELECT * FROM pg_shadow",
    "SELECT * FROM public.orders",
    "SELECT * FROM salaries",
    "SELECT pg_sleep(60)",
    "SELECT pg_read_file('/etc/passwd')",
])
def test_refuses_everything_else(sql):
    with pytest.raises(UnsafeQuery):
        check(sql, TABLES)
