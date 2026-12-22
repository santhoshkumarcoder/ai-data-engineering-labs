"""Read-only access to PostgreSQL."""

from dataclasses import dataclass
from decimal import Decimal

import psycopg

# has_column_privilege hides columns the role may not read, such as customer emails.
SCHEMA_QUERY = """
SELECT c.relname, obj_description(c.oid), a.attname, format_type(a.atttypid, a.atttypmod),
       col_description(c.oid, a.attnum)
FROM pg_class c
JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
WHERE c.relnamespace = %s::regnamespace AND c.relkind IN ('r', 'v', 'm', 'p')
  AND has_column_privilege(c.oid, a.attnum, 'SELECT')
ORDER BY c.relname, a.attnum
"""
KEY_QUERY = """
SELECT conrelid::regclass::text, pg_get_constraintdef(oid) FROM pg_constraint
WHERE connamespace = %s::regnamespace AND contype = 'f' ORDER BY 1, 2
"""


@dataclass
class Result:
    columns: list[str]
    rows: list[tuple]
    truncated: bool = False


class Database:
    def __init__(self, url: str, schema: str = "store", max_rows: int = 200, timeout_ms: int = 5000):
        self.url, self.schema = url, schema
        self.max_rows, self.timeout_ms = max_rows, timeout_ms
        self.tables: set[str] = set()
        self.description = self._describe()

    def _connect(self):
        conn = psycopg.connect(self.url, connect_timeout=5)
        conn.read_only = True
        conn.execute("SELECT set_config('statement_timeout', %s, false), set_config('search_path', %s, false)",
                     (str(self.timeout_ms), self.schema))
        return conn

    def _describe(self) -> str:
        """Describe tables, columns and their comments in text the model can read."""
        with self._connect() as conn:
            columns = conn.execute(SCHEMA_QUERY, (self.schema,)).fetchall()
            keys = conn.execute(KEY_QUERY, (self.schema,)).fetchall()
            self.tables = {row[0] for row in columns}
            if not self.tables:
                raise RuntimeError(f"No readable tables in schema {self.schema}. Has the data been loaded?")
            lines, current = [], None
            for table, table_note, column, kind, note in columns:
                if table != current:
                    lines.append(f"\nTable {table}: {table_note or ''}")
                    current = table
                lines.append(f"  {column} {kind}" + (f" -- {note}" if note else ""))
            lines.append("\nForeign keys:")
            lines += [f"  {table}: {definition}" for table, definition in keys]
            if "orders" in self.tables:
                first, last = conn.execute("SELECT min(ordered_at)::date, max(ordered_at)::date FROM orders").fetchone()
                lines.append(f"\nOrders run from {first} to {last}. Treat {last} as today for relative dates.")
        return "\n".join(lines).strip()

    def run(self, sql: str) -> Result:
        """Run one query, reading at most max_rows rows."""
        # A server-side cursor fetches only what we need, and only accepts SELECT.
        with self._connect() as conn, conn.cursor(name="ask_db") as cur:
            cur.execute(sql)
            rows = cur.fetchmany(self.max_rows + 1)
            columns = [c.name for c in cur.description]
        clean = [tuple(float(v) if isinstance(v, Decimal) else v for v in row) for row in rows]
        return Result(columns, clean[: self.max_rows], len(clean) > self.max_rows)
