"""Read PostgreSQL connection settings for the E2E runner."""

import os
from pathlib import Path

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

ENV_FILE = Path(__file__).with_name(".env")


def read_test_env():
    if not ENV_FILE.exists():
        return os.environ

    settings = {}
    for number, line in enumerate(ENV_FILE.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator or not key.strip():
            raise SystemExit(f"tests/.env, строка {number}: ожидается KEY=VALUE")
        settings[key.strip()] = value.strip()
    return settings


def postgres_url() -> URL:
    settings = read_test_env()
    dsn = settings.get("DATABASE_URL")
    if dsn:
        try:
            url = make_url(dsn)
        except (ArgumentError, ValueError):
            raise SystemExit("Некорректный DATABASE_URL в настройках тестов") from None
        if url.get_backend_name() != "postgresql":
            raise SystemExit("Тестам требуется PostgreSQL")
        if "dbname" in url.query:
            raise SystemExit("Укажи имя базы в пути DATABASE_URL, без параметра dbname")
        if url.drivername == "postgresql":
            url = url.set(drivername="postgresql+psycopg")
        return url

    user = settings.get("POSTGRES_USER")
    password = settings.get("POSTGRES_PASSWORD")
    if not user or password is None:
        raise SystemExit(
            "Укажи POSTGRES_USER и POSTGRES_PASSWORD или DATABASE_URL в tests/.env. "
            "Шаблон: tests/.env.example"
        )

    try:
        port = int(settings.get("DB_PORT", "5432"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise SystemExit("DB_PORT должен быть целым числом от 1 до 65535") from None

    return URL.create(
        "postgresql+psycopg",
        username=user,
        password=password,
        host=settings.get("DB_HOST", "127.0.0.1"),
        port=port,
    )
