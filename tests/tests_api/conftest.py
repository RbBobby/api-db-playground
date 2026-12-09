import pytest

from tests.clients.api_client import ApiClient
from tests.services.api.orders_service import OrdersService
from tests.services.api.products_service import ProductsService
from tests.services.db.orders_db_service import OrdersDbService
from tests.services.db.products_db_service import ProductsDbService


@pytest.fixture
def api_client(client):
    return ApiClient(client)


@pytest.fixture
def products_service(api_client):
    return ProductsService(api_client)


@pytest.fixture
def orders_service(api_client):
    return OrdersService(api_client)


@pytest.fixture
def products_db_service(db_client):
    return ProductsDbService(db_client)


@pytest.fixture
def orders_db_service(db_client):
    return OrdersDbService(db_client)


@pytest.fixture
def two_order_items():
    return [{"product_id": 1, "quantity": 2}, {"product_id": 2, "quantity": 3}]
