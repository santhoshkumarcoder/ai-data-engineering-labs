# Online store dataset

Synthetic data for a small online store, shared by the projects in this repo. It covers orders from January 2025 to November 2026. All names and emails are made up.

| Table | Rows |
|---|---|
| customers | 400 |
| products | 24 |
| orders | 3,000 |
| order_items | 4,921 |
| returns | 310 |

`load.py` creates the `store` schema in PostgreSQL, loads the CSVs and creates a read-only role, `store_reader`. Set `ADMIN_DATABASE_URL` to use a database other than the local default. Running it again replaces the `store` schema.

`generate.py` recreates the CSVs. It uses a fixed seed, so the data does not change between runs.

The passwords here are for local development only.
