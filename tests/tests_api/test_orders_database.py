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
        USER_ID = 2
        EXPECTED_EMAIL = "maria@example.com"
        NOTEBOOK_PRICE = Decimal("100.00")
        PEN_PRICE = Decimal("25.50")
        NOTEBOOK_QTY = 2
        PEN_QTY = 3

        expected_items_payload = [
            {"product_id": 1, "quantity": NOTEBOOK_QTY},
            {"product_id": 2, "quantity": PEN_QTY}
        ]
        expected_total_amount = NOTEBOOK_PRICE * NOTEBOOK_QTY + PEN_PRICE * PEN_QTY

        expected_db_details = [
            {
                "email": EXPECTED_EMAIL,
                "status": "created",
                "total_amount": Decimal(expected_total_amount),
                "product_id": 1,
                "quantity": NOTEBOOK_QTY,
                "unit_price": NOTEBOOK_PRICE,
            },
            {
                "email": EXPECTED_EMAIL,
                "status": "created",
                "total_amount": Decimal(expected_total_amount),
                "product_id": 2,
                "quantity": PEN_QTY,
                "unit_price": PEN_PRICE,
            },
        ]
        order = orders_service.create_order(user_id=2, items=two_order_items)

        with allure.step("Проверка покупателя, cумму и корректность созданного заказа"):
            assert order.user_id == USER_ID
            assert order.status == "created"
            assert order.total_amount == expected_total_amount

            actual_db_details = orders_db_service.order_details(order.id)
            assert actual_db_details == expected_db_details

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

    @allure.story("Полный цикл заказа")
    @allure.title("Создание и отмена заказа восстанавливают остаток товара")
    def test_create_and_cancel_order_restores_stock(self, orders_service, orders_db_service):
        PRODUCT_ID = 4
        USER_ID = 1
        # 1. Узнаем начальный остаток через БД
        initial_stock = orders_db_service.get_product_stock(PRODUCT_ID)
        order_items = [{"product_id": PRODUCT_ID, "quantity": 1}]
        order = orders_service.create_order(user_id=USER_ID, items=order_items)
        assert order.status == "created"

        stock_after_create = orders_db_service.get_product_stock(PRODUCT_ID)
        assert stock_after_create == initial_stock - 1

        cancel_response = orders_service.cancel_order(order.id)
        assert cancel_response.status == "cancelled"

        final_stock = orders_db_service.get_product_stock(PRODUCT_ID)
        assert final_stock == initial_stock

        db_order = orders_db_service.order_details(order.id)
        assert db_order[0]["status"] == "cancelled"
