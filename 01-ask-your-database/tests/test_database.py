"""The database must refuse writes by itself, even if the guard is bypassed."""

import psycopg
import pytest

from ask_db.database import Database


def test_description_has_definitions_but_no_email(database):
    assert database.tables == {"customers", "products", "orders", "order_items", "returns"}
    assert "Revenue = quantity * unit_price" in database.description
    assert "email" not in database.description


def test_email_is_not_readable(database):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        database.run("SELECT email FROM customers")


def test_role_cannot_write_even_outside_read_only_mode(database):
    with psycopg.connect(database.url) as conn:
        conn.execute("SET default_transaction_read_only = off")
        conn.commit()
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DELETE FROM store.returns")


def test_rows_are_capped(database):
    small = Database(database.url, max_rows=5)
    result = small.run("SELECT order_id FROM orders ORDER BY order_id")
    assert [r[0] for r in result.rows] == [1, 2, 3, 4, 5]
    assert result.truncated


def test_slow_queries_are_stopped(database):
    impatient = Database(database.url, timeout_ms=200)
    with pytest.raises(psycopg.errors.QueryCanceled):
        impatient.run("SELECT pg_sleep(5)")
