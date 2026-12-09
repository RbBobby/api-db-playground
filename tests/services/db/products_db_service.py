import allure

from tests.clients.db_client import DbClient


class ProductsDbService:
    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    @allure.step("Прочитать товар {product_id} из PostgreSQL")
    def product_rows(self, product_id: int):
        return self.db_client.execute(
            "SELECT name, price, stock FROM products WHERE id = :product_id",
            product_id=product_id,
        )

    @allure.step("Прочитать остатки товаров из PostgreSQL")
    def stocks(self):
        rows = self.db_client.execute("SELECT id, stock FROM products ORDER BY id")
        return {row["id"]: row["stock"] for row in rows}
