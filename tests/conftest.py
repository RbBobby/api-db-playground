import os
import re

import httpx
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from tests.clients.db_client import DbClient
from tools.seed import seed


@pytest.fixture(scope="session")
def db_engine():
    database_url = os.getenv("DATABASE_URL")
    api_url = os.getenv("E2E_API_URL")
    if os.getenv("TEST_RUN_ACTIVE") != "1" or not database_url or not api_url:
        raise pytest.UsageError("Запускайте тесты через python -m tests.run_tests")

    url = make_url(database_url)
    if url.get_backend_name() != "postgresql" or not re.fullmatch(
        r"playground_test_[0-9a-f]{32}", url.database or ""
    ):
        raise pytest.UsageError("Для прогона нужна временная БД из python -m tests.run_tests")

    engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def db_session_factory(db_engine):
    return sessionmaker(db_engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def demo_data(db_session_factory):
    with db_session_factory.begin() as db:
        db.execute(text("TRUNCATE order_items, orders, products, users RESTART IDENTITY"))
        seed(db)


@pytest.fixture
def client():
    with httpx.Client(base_url=os.environ["E2E_API_URL"], timeout=10, trust_env=False) as client:
        yield client


@pytest.fixture
def db_client(db_engine):
    return DbClient(db_engine)


@pytest.fixture
def sql(db_client):
    return db_client.execute


@pytest.fixture
def snapshot(sql):
    def read():
        return {
            table: sql(f"SELECT * FROM {table} ORDER BY id")
            for table in ("users", "products", "orders", "order_items")
        }

    return read
