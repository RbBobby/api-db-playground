from decimal import Decimal

import allure

from tests.clients.api_client import ApiClient
from tests.services.api.models import ProductResponse


class ProductsService:
    def __init__(self, api_client: ApiClient):
        self.api_client = api_client

    @allure.step("Создать товар «{name}»")
    def create_product(self, name: str, price: Decimal, stock: int) -> ProductResponse:
        response = self.api_client.post(
            "/products", json={"name": name, "price": str(price), "stock": stock}
        )
        assert response.status_code == 201, f"Ожидали HTTP 201, получили {response.status_code}"
        return ProductResponse.model_validate_json(response.content)

    @allure.step("Получить товар {product_id}")
    def get_product(self, product_id: int) -> ProductResponse:
        response = self.api_client.get(f"/products/{product_id}")
        assert response.status_code == 200, f"Ожидали HTTP 200, получили {response.status_code}"
        return ProductResponse.model_validate_json(response.content)
