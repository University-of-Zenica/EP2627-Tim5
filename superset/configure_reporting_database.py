import json
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from superset_api import DATABASE_NAME, SCHEMA_NAME, SupersetAPI


def main():
    api = SupersetAPI()
    databases = api.get_all_records("/api/v1/database/")
    if any(database["database_name"] == DATABASE_NAME for database in databases):
        print(f"Superset database connection already exists: {DATABASE_NAME}")
        return

    database_url = URL.create(
        "postgresql+psycopg2",
        username=os.environ["SUPERSET_READER_USER"],
        password=os.environ["SUPERSET_READER_PASSWORD"],
        host="postgres",
        port=5432,
        database=os.environ["POSTGRES_DB"],
        query={"options": f"-csearch_path={SCHEMA_NAME}"},
    ).render_as_string(hide_password=False)

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    finally:
        engine.dispose()

    api.request(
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
    )
    print(f"Registered and tested Superset database connection: {DATABASE_NAME}")


if __name__ == "__main__":
    main()
