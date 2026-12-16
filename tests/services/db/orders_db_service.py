import allure

from tests.clients.db_client import DbClient


class OrdersDbService:
    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    @allure.step("Найти покупателя и товары заказа {order_id} через JOIN")
    def order_details(self, order_id: int):
        return self.db_client.execute(
            """
            SELECT u.email, o.status, o.total_amount, p.id AS product_id,
                   oi.quantity, oi.unit_price
            FROM orders AS o
            JOIN users AS u ON u.id = o.user_id
            JOIN order_items AS oi ON oi.order_id = o.id
            JOIN products AS p ON p.id = oi.product_id
            WHERE o.id = :order_id
            ORDER BY p.id
            """,
            order_id=order_id,
        )

    @allure.step("Прочитать ID заказов пользователя {user_id} из PostgreSQL")
    def user_order_ids(self, user_id: int):
        rows = self.db_client.execute(
            "SELECT id FROM orders WHERE user_id = :user_id ORDER BY id", user_id=user_id
        )
        return [row["id"] for row in rows]

    @allure.step("Прочитать позиции заказа {order_id} из PostgreSQL")
    def order_items(self, order_id: int):
        return self.db_client.execute(
            """
            SELECT id, order_id, product_id, quantity, unit_price
            FROM order_items WHERE order_id = :order_id ORDER BY id
            """,
            order_id=order_id,
        )

    @allure.step("Прочитать статус и сумму заказа {order_id} из PostgreSQL")
    def order_state(self, order_id: int):
        return self.db_client.execute(
            "SELECT status, cancelled_at, total_amount FROM orders WHERE id = :order_id",
            order_id=order_id,
        )

    @allure.step("Прочитать текущий остаток товара {product_id} из PostgreSQL")
    def get_product_stock(self, product_id: int) -> int:
        result = self.db_client.execute(
            "SELECT stock FROM products WHERE id = :product_id",
            product_id=product_id,
        )
        return result[0]["stock"] if result else 0
