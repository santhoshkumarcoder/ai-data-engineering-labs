"""Checks a model-written query before it reaches the database.

This gives the model a clear error it can fix. It is not the only protection:
the database role is read-only too, so a query that slipped past would still fail.
"""

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
             exp.Command, exp.Into, exp.Lock, exp.Copy, exp.Set)
# Functions sqlglot does not model itself. Anything else unknown is refused, which
# keeps out pg_sleep, pg_read_file, dblink and similar.
EXTRA_FUNCTIONS = {"age", "to_char", "make_date", "percent_rank", "cume_dist", "date_part", "isfinite"}


class UnsafeQuery(ValueError):
    """The query is not a single read-only SELECT over the allowed tables."""


def check(sql: str, allowed_tables: set[str], schema: str = "store") -> str:
    """Return the query without a trailing semicolon, or raise UnsafeQuery."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except SqlglotError as error:
        raise UnsafeQuery(f"The SQL could not be parsed: {error}") from error

    if len(statements) != 1:
        raise UnsafeQuery("Write exactly one SQL statement.")
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        raise UnsafeQuery("Only SELECT queries are allowed.")
    if found := tree.find(*FORBIDDEN):
        raise UnsafeQuery(f"{found.key.upper()} is not allowed in a read-only query.")

    ctes = {cte.alias.lower() for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if isinstance(table.this, exp.Func):  # e.g. FROM generate_series(...)
            continue
        name, prefix = table.name.lower(), table.db.lower()
        if table.catalog or prefix not in ("", schema):
            raise UnsafeQuery(f"Table {table.sql()} is outside the {schema} schema.")
        if name not in allowed_tables and (prefix or name not in ctes or name.startswith("pg_")):
            raise UnsafeQuery(f"Unknown table {name}. Available: {', '.join(sorted(allowed_tables))}.")

    for function in tree.find_all(exp.Anonymous):
        if function.name.lower() not in EXTRA_FUNCTIONS:
            raise UnsafeQuery(f"Function {function.name} is not allowed.")

    return sql.strip().rstrip(";").strip()
