import allure
from httpx import Client


class ApiClient:
    def __init__(self, client: Client):
        self.client = client

    @allure.step("Выполнить GET-запрос к {path}")
    def get(self, path: str):
        return self.client.get(path)

    @allure.step("Выполнить POST-запрос к {path}")
    def post(self, path: str, **kwargs):
        return self.client.post(path, **kwargs)
