import allure
from pydantic import TypeAdapter

from tests.clients.api_client import ApiClient
from tests.services.api.models import OrderResponse


order_list_adapter = TypeAdapter(list[OrderResponse])


class OrdersService:
    def __init__(self, api_client: ApiClient):
        self.api_client = api_client


    @allure.step("Создать заказ для пользователя {user_id}")
    def create_order(self, user_id: int, items: list[dict[str, int]]) -> OrderResponse:
        response = self.api_client.post("/orders", json={"user_id": user_id, "items": items})
        assert response.status_code == 201, f"Ожидали HTTP 201, получили {response.status_code}"
        return OrderResponse.model_validate_json(response.content)

    @allure.step("Получить заказы пользователя {user_id}")
    def get_user_orders(self, user_id: int) -> list[OrderResponse]:
        response = self.api_client.get(f"/users/{user_id}/orders")
        assert response.status_code == 200, f"Ожидали HTTP 200, получили {response.status_code}"
        return order_list_adapter.validate_json(response.content)

    @allure.step("Отменить заказ {order_id}")
    def cancel_order(self, order_id: int) -> OrderResponse:
        response = self.api_client.post(f"/orders/{order_id}/cancel")
        assert response.status_code == 200, f"Ожидали HTTP 200, получили {response.status_code}"
        return OrderResponse.model_validate_json(response.content)
