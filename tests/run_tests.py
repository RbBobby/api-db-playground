"""Run pytest against a separate HTTP server and a disposable PostgreSQL database."""
from contextlib import contextmanager
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from tests.db_config import postgres_url

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def live_api(env):
    with TemporaryDirectory(prefix="playground-e2e-") as temp_dir:
        port_file = Path(temp_dir) / "port"
        process = subprocess.Popen(
            [sys.executable, "-m", "tests.e2e_server", str(port_file)], cwd=ROOT, env=env,
        )
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise SystemExit(f"Тестовый API завершился с кодом {process.returncode}")
                if port_file.exists():
                    api_url = f"http://127.0.0.1:{port_file.read_text().strip()}"
                    with httpx.Client(timeout=1, trust_env=False) as client:
                        try:
                            response = client.get(f"{api_url}/health")
                        except httpx.RequestError:
                            pass
                        else:
                            if response.status_code == 200 and response.json().get("database") == "ok":
                                break
                time.sleep(0.1)
            else:
                raise SystemExit("Тестовый API не прошёл /health за 30 секунд")

            print(f"Тестовый API: {api_url}", flush=True)
            yield api_url
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def main():
    source = postgres_url()
    name = "playground_test_" + uuid.uuid4().hex
    # Имя генерируется здесь, оно не берётся из пользовательского DATABASE_URL.
    test_url = source.set(database=name)
    admin = create_engine(
        source.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        connect_args={"connect_timeout": 5},
    )
    env = {**os.environ, "DATABASE_URL": test_url.render_as_string(hide_password=False),
           "TEST_RUN_ACTIVE": "1"}
    result = 1
    created = False
    try:
        try:
            with admin.connect() as connection:
                connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
        except OperationalError as error:
            raise SystemExit(f"Не удалось подключиться к тестовому PostgreSQL:\n{error.orig}") from None
        created = True
        print(f"Изолированная тестовая база: {name}", flush=True)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                       cwd=ROOT, env=env, check=True)
        with live_api(env) as api_url:
            test_env = {**env, "E2E_API_URL": api_url}
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "-c", "tests/pytest.ini", *sys.argv[1:]],
                cwd=ROOT, env=test_env,
            ).returncode
    finally:
        try:
            if created:
                with admin.connect() as connection:
                    connection.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
                print("Тестовая база удалена.", flush=True)
        finally:
            admin.dispose()
    return result


if __name__ == "__main__":
    raise SystemExit(main())
