from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine


class DbClient:
    def __init__(self, engine: Engine):
        self.engine = engine

    def execute(self, query: str, **params: Any) -> list[dict[str, Any]]:
        with self.engine.begin() as connection:
            result = connection.execute(text(query), params)
            if not result.returns_rows:
                return []
            return [dict(row) for row in result.mappings()]
