from decimal import Decimal

import allure
import pytest


@allure.epic("API магазина")
@allure.feature("Товары")
@allure.story("Создание товара")
@pytest.mark.api
@pytest.mark.database
@pytest.mark.products
@pytest.mark.regress
class TestProductsDatabase:
    @allure.title("Товар с нулевым остатком сохраняется с точной ценой")
    def test_create_product_persists_price_and_zero_stock(self, products_service, products_db_service):
        price = Decimal("19.95")
        product = products_service.create_product(name="Тетрадь", price=price, stock=0)

        with allure.step("Сверить название, цену и остаток в PostgreSQL"):
            assert products_db_service.product_rows(product.id) == [
                {"name": "Тетрадь", "price": price, "stock": 0},
            ]
            assert (product.name, product.price, product.stock) == ("Тетрадь", price, 0)

        with allure.step("Сверить ответы создания и получения товара"):
            assert products_service.get_product(product.id) == product
