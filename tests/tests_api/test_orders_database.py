from decimal import Decimal

import allure
import pytest


@allure.epic("API магазина")
@allure.feature("Заказы")
@pytest.mark.api
@pytest.mark.database
@pytest.mark.orders
@pytest.mark.regress
class TestOrdersDatabase:
    @allure.story("Создание заказа")
    @allure.title("В базе заказ связан с покупателем и обоими товарами")
    def test_order_links_customer_and_products(self, orders_service, orders_db_service, two_order_items):
        order = orders_service.create_order(user_id=2, items=two_order_items)

        with allure.step("Сверить владельца, сумму и позиции созданного заказа"):
            assert order.user_id == 2
            assert order.status == "created"
            assert order.total_amount == Decimal("276.50")
            assert orders_db_service.order_details(order.id) == [
                {
                    "email": "maria@example.com",
                    "status": "created",
                    "total_amount": Decimal("276.50"),
                    "product_id": 1,
                    "quantity": 2,
                    "unit_price": Decimal("100.00"),
                },
                {
                    "email": "maria@example.com",
                    "status": "created",
                    "total_amount": Decimal("276.50"),
                    "product_id": 2,
                    "quantity": 3,
                    "unit_price": Decimal("25.50"),
                },
            ]

    @allure.story("Список заказов пользователя")
    @allure.title("API возвращает только заказы выбранного пользователя")
    def test_list_orders_filters_by_user(self, orders_service, orders_db_service):
        items = [{"product_id": 1, "quantity": 1}]
        first_order = orders_service.create_order(user_id=2, items=items)
        orders_service.create_order(user_id=1, items=items)
        second_order = orders_service.create_order(user_id=2, items=items)

        with allure.step("Сверить список заказов пользователя с PostgreSQL"):
            orders = orders_service.get_user_orders(user_id=2)
            assert orders == [first_order, second_order]
            assert [order.id for order in orders] == orders_db_service.user_order_ids(2)

        with allure.step("Проверить пустой список у пользователя без заказов"):
            assert orders_service.get_user_orders(user_id=3) == []

    @allure.story("Отмена заказа")
    @allure.title("Отмена возвращает остатки и сохраняет историю заказа")
    def test_cancel_restores_stock_and_keeps_history(
        self, orders_service, orders_db_service, products_db_service, two_order_items, snapshot
    ):
        initial_stock = products_db_service.stocks()
        order = orders_service.create_order(user_id=1, items=two_order_items)

        with allure.step("Проверить списание обеих позиций при создании заказа"):
            original_items = orders_db_service.order_items(order.id)
            assert len(original_items) == 2
            assert products_db_service.stocks() == {
                **initial_stock, 1: initial_stock[1] - 2, 2: initial_stock[2] - 3,
            }

        cancelled = orders_service.cancel_order(order.id)

        with allure.step("Проверить статус в базе, историю заказа и возврат остатков"):
            assert cancelled.status == "cancelled"
            assert cancelled.cancelled_at is not None
            assert orders_db_service.order_state(order.id) == [
                {
                    "status": "cancelled",
                    "cancelled_at": cancelled.cancelled_at,
                    "total_amount": Decimal("276.50"),
                },
            ]
            assert orders_db_service.order_items(order.id) == original_items
            assert products_db_service.stocks() == initial_stock

        with allure.step("Убедиться, что повторная отмена не меняет данные"):
            after_cancel = snapshot()
            assert orders_service.cancel_order(order.id) == cancelled
            assert snapshot() == after_cancel
