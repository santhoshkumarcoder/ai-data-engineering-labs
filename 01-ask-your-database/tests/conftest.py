import os

import psycopg
import pytest

from ask_db.database import Database

URL = os.environ.get("DATABASE_URL", "postgresql://store_reader:store_reader@127.0.0.1:5432/store")


@pytest.fixture(scope="session")
def database():
    try:
        return Database(URL)
    except psycopg.OperationalError as error:
        pytest.fail(f"The tests need the loaded database (see README): {error}")
