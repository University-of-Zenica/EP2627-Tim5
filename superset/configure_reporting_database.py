import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sqlalchemy import create_engine
from sqlalchemy.engine import URL


SUPERSET_URL = os.environ["SUPERSET_URL"].rstrip("/")
DATABASE_NAME = "Sales Reporting PostgreSQL"


def request_json(method, path, payload=None, access_token=None):
    headers = {"Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    if access_token:
        headers["Authorization"] = "Bearer " + access_token

    request = Request(
        SUPERSET_URL + path,
        data=body,
        headers=headers,
        method=method,
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(
            f"Superset API request {method} {path} failed with HTTP {error.code}"
        ) from None


def main():
    login = request_json(
        "POST",
        "/api/v1/security/login",
        {
            "username": os.environ["SUPERSET_ADMIN_USERNAME"],
            "password": os.environ["SUPERSET_ADMIN_PASSWORD"],
            "provider": "db",
            "refresh": True,
        },
    )
    access_token = login.get("access_token")
    if not access_token:
        raise RuntimeError("Superset API login response did not contain an access token")

    databases = request_json("GET", "/api/v1/database/", access_token=access_token)
    if not isinstance(databases.get("result"), list):
        raise RuntimeError("Superset database API returned an unexpected response")
    if any(
        database.get("database_name") == DATABASE_NAME
        for database in databases["result"]
    ):
        print(f"Superset database connection already exists: {DATABASE_NAME}")
        return

    database_url = URL.create(
        "postgresql+psycopg2",
        username=os.environ["SUPERSET_READER_USER"],
        password=os.environ["SUPERSET_READER_PASSWORD"],
        host="postgres",
        port=5432,
        database=os.environ["POSTGRES_DB"],
        query={"options": f"-csearch_path={os.environ['DBT_SCHEMA']}"},
    ).render_as_string(hide_password=False)

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    finally:
        engine.dispose()

    request_json(
        "POST",
        "/api/v1/database/",
        {
            "database_name": DATABASE_NAME,
            "sqlalchemy_uri": database_url,
            "expose_in_sqllab": True,
            "allow_ctas": False,
            "allow_cvas": False,
            "allow_dml": False,
            "allow_file_upload": False,
            "allow_run_async": False,
            "extra": json.dumps({"metadata_params": {}, "engine_params": {}}),
        },
        access_token=access_token,
    )
    print(f"Registered and tested Superset database connection: {DATABASE_NAME}")


if __name__ == "__main__":
    main()
