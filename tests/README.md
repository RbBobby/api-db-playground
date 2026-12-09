# Сквозные API-тесты с PostgreSQL в api-db-playground

Разберём, как запустить учебный магазин в отдельном тестовом окружении, отправить настоящий HTTP-запрос и проверить сохранённые данные через SQL. Примеры взяты из [репозитория api-db-playground](https://github.com/RbBobby/api-db-playground).

## Что делает API-тест сквозным

Сценарий создания товара проходит через HTTP, обработчик FastAPI и PostgreSQL. `pytest` работает в одном процессе, а FastAPI обслуживает запросы в другом, под Uvicorn. Например, тест отправляет `POST /products`, получает HTTP 201 и через отдельное подключение к PostgreSQL читает запись по ID из ответа.

```mermaid
flowchart TD
    T["Сценарий pytest"] --> A["ApiClient"]
    T --> D["DbClient"]
    A -->|"HTTP по loopback"| S["FastAPI под Uvicorn"]
    S --> P["Временная PostgreSQL-база"]
    D -->|"SELECT"| P
```

**Loopback** — локальный сетевой интерфейс `127.0.0.1`. Запрос идёт по HTTP через сокет на том же компьютере. Браузер для этих сценариев не нужен. Проверки HTML и статических файлов также ходят по HTTP.

| Где искать | За что отвечает |
|---|---|
| `tests/run_tests.py` | Создаёт временную базу, применяет миграции, запускает API и pytest. |
| `tests/e2e_server.py` | Поднимает Uvicorn отдельным процессом на свободном локальном порту. |
| `tests/.env`, `tests/db_config.py` | Хранят и загружают параметры подключения к PostgreSQL для тестов. |
| `tests/conftest.py` | Создаёт HTTP-клиент и подключение к БД. Перед каждым тестом загружает исходные данные в тестовую базу. |
| `tests/clients/` | Выполняют HTTP и SQL соответственно. |
| `tests/services/` | Содержат конкретные операции магазина и запросы к его таблицам. |
| `tests/tests_api/` | Четыре сценария урока по товарам, заказам, связям и остаткам. |

## Как устроен прогон

1. `tests.run_tests` создаёт базу `playground_test_<uuid>` и применяет миграции Alembic.
2. Запускает Uvicorn на свободном порту и ждёт, пока `GET /health` подтвердит готовность PostgreSQL.
3. Передаёт pytest адрес API через `E2E_API_URL` и подключение к временной базе через `DATABASE_URL`. FastAPI подключается к той же временной базе.
4. Перед каждым сценарием фикстура восстанавливает исходное состояние таблиц этой базы. После прогона скрипт останавливает Uvicorn и удаляет временную базу.

У каждого прогона свои база и порт. Поэтому два отдельных запуска можно выполнять одновременно на одном тестовом PostgreSQL. Роль БД должна иметь право создавать базы. При принудительном завершении процесса временная база может остаться. Её имя видно в выводе запуска. При использовании выделенного Compose остановка через `down` удаляет весь временный экземпляр PostgreSQL.

## Первый запуск с компьютера

Все команды выполняются из корня `api-db-playground`. Для примеров нужен Python 3.11 и Docker Compose. Если Python 3.11 доступен по другому пути, используй этот путь в первой команде.

```bash
python3.11 -m venv .venv311
.venv311/bin/python -m pip install -r requirements.txt
cp -n tests/.env.example tests/.env
docker compose -f tests/compose.e2e.yml up -d --wait
```

Этот Compose поднимает только тестовый PostgreSQL на порту `25432` с временным хранилищем. Сам API и pytest запускаются с компьютера.

```bash
.venv311/bin/python -m tests.run_tests -q
```

В начале появятся имя тестовой базы и адрес API, например `http://127.0.0.1:62517`. В конце pytest покажет итог, а раннер подтвердит удаление базы. Чтобы остановить выделенный PostgreSQL:

```bash
docker compose -f tests/compose.e2e.yml down
```

### Если PostgreSQL уже доступен

Скопируй `tests/.env.example` в `tests/.env` и укажи хост, порт, пользователя и пароль своего PostgreSQL. Для экземпляра на порту `15432` достаточно заменить `DB_PORT`, если остальные параметры совпадают. Роль должна иметь право `CREATEDB` и доступ к служебной базе `postgres`.

```dotenv
DB_HOST=127.0.0.1
DB_PORT=15432
POSTGRES_USER=playground
POSTGRES_PASSWORD=playground_local
```

Можно задать `DATABASE_URL` в том же файле. Он имеет приоритет над отдельными полями. Имя временной базы всё равно генерирует раннер. Значения записываются как `КЛЮЧ=значение` без кавычек, комментарии начинаются с `#` на отдельной строке. Пароль в отдельных полях пишется буквально, а в URL специальные символы кодируются в формате URL. Файл `tests/.env` исключён из Git.

Раннер читает `tests/.env` автоматически. Если файла нет, можно передать те же параметры переменными окружения, например в CI. Корневой `.env` используется при запуске магазина через Docker Compose.

```bash
.venv311/bin/python -m tests.run_tests -q -m database
```

### Как выбрать сценарии и получить отчёт

К одной из команд запуска можно добавить аргументы pytest.

| Аргументы после `tests.run_tests` | Что будет запущено |
|---|---|
| `-q` | Весь Python-набор. |
| `-q -m database` | Четыре сценария урока с меткой `database`. |
| `-q -k concurrent` | Сценарии конкурентной покупки и отмены. |
| `-vv tests/tests_api/test_products_database.py` | Сценарий создания товара, с подробным выводом. |
| `-q -m database --alluredir=allure-results` | Четыре сценария со сбором результатов Allure. |

Первое `-m` в команде `python -m tests.run_tests` запускает модуль Python. Второе, в `-m database`, передаётся pytest и фильтрует тесты по метке. Если установлен Allure CLI, открой отчёт командой `allure serve allure-results`.

### Запуск из VS Code или Cursor

1. Открой в редакторе корень `api-db-playground` и запусти тестовый PostgreSQL из `tests/compose.e2e.yml`.
2. Для обычного прогона выбери **Tasks: Run Task → Run API + PostgreSQL tests**.
3. Для отладки поставь breakpoint в сценарии и запусти **Debug API + PostgreSQL tests** через **Run and Debug**. Подключение к дочернему процессу pytest включено в `.vscode/launch.json`.

Оба профиля используют `.venv311`, метку `database` и параметры подключения из `tests/.env`.

## Разбор одного теста

В `tests/tests_api/test_products_database.py` товар создаётся через API. Из ответа берём ID, по которому сервис БД ищет запись:

```python
price = Decimal("19.95")
product = products_service.create_product(name="Тетрадь", price=price, stock=0)

with allure.step("Сверить название, цену и остаток в PostgreSQL"):
    assert products_db_service.product_rows(product.id) == [
        {"name": "Тетрадь", "price": price, "stock": 0},
    ]
    assert (product.name, product.price, product.stock) == ("Тетрадь", price, 0)
```

`ProductsService` определяет ручку, собирает JSON, проверяет HTTP 201 и превращает ответ в Pydantic-модель. `ProductsDbService` вызывает `DbClient` с SQL-запросом:

```sql
SELECT name, price, stock
FROM products
WHERE id = :product_id
```

Значение `product_id` передаётся отдельным параметром. Через HTTP проверяем ответ приложения, через SQL — фактическое состояние записи. Для проверки конкретной стоимости используем `Decimal("19.95")`.

В тестах заказов подход тот же. `POST /orders` создаёт заказ, после чего `OrdersDbService.order_details()` через `JOIN` связывает `orders`, `users`, `order_items` и `products`. Это даёт возможность сверить покупателя и обе позиции. При отмене отдельными проверками сверяются статус заказа, сохранность позиций и восстановление остатков.

## Если запуск остановился

| Сообщение | Что проверить |
|---|---|
| `command not found: python3.11` | Проверь доступные версии через `which -a python3 python3.11`. На Mac с Homebrew команда может лежать по пути `/opt/homebrew/bin/python3.11`. |
| `Connection refused` на порту PostgreSQL | Запущен ли PostgreSQL и совпадает ли `DB_PORT` с опубликованным портом. Для выделенного экземпляра проверь `docker compose -f tests/compose.e2e.yml ps`. |
| `password authentication failed` | Проверь порт и учётные данные. На `5432` может работать другой PostgreSQL. Если задана `DATABASE_URL`, она имеет приоритет над `DB_HOST` и `DB_PORT`. |
| `permission denied to create database` | Роли PostgreSQL требуется `CREATEDB`. В выделенном экземпляре из гайда начальная роль уже обладает необходимыми правами. |
| `Запускайте тесты через python -m tests.run_tests` | Запущен обычный pytest. Используй раннер, чтобы поднять сервер и создать временную БД. |
| Тестовый API не прошёл `/health` | Посмотри, что Uvicorn вывел перед ошибкой, и проверь доступность БД. |

## Шпаргалка

- **Действие:** HTTP через API-сервис.
- **Состояние данных:** SQL через сервис БД.
- **Подготовка, запуск и очистка:** `python -m tests.run_tests`.
- **Только сценарии урока:** `-m database`.
- **Отдельный PostgreSQL:** `tests/compose.e2e.yml`, порт `25432`.
- **Отладка теста:** breakpoint и профиль **Debug API + PostgreSQL tests**.
