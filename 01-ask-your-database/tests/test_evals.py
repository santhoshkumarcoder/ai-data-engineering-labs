"""The scoring must be right too, or the accuracy number means nothing."""

import yaml

from ask_db.database import Result
from ask_db.guard import check
from evals.run import QUESTIONS, matches

EXPECTED = Result(["category", "sum"], [("Beauty", 10.123), ("Sports", 5.0)])


def test_reference_queries_are_valid_and_return_data(database):
    cases = [c for c in yaml.safe_load(QUESTIONS.read_text(encoding="utf-8")) if "sql" in c]
    assert len(cases) == 16
    for case in cases:
        check(case["sql"], database.tables)
        rows = database.run(case["sql"]).rows
        assert rows and all(value is not None for row in rows for value in row), case["question"]


def test_accepts_other_names_order_rounding_and_extra_columns():
    assert matches(EXPECTED, Result(["revenue", "orders", "name"], [(5, 3, "Sports"), (10.12, 9, "Beauty")]))


def test_rejects_wrong_values_and_row_counts():
    assert not matches(EXPECTED, Result(["c", "r"], [("Beauty", 10.5), ("Sports", 5.0)]))
    assert not matches(EXPECTED, Result(["c", "r"], [("Beauty", 10.12)]))
    assert not matches(EXPECTED, Result(["c", "r"], [("Beauty", 5.0), ("Sports", 10.12)]))
