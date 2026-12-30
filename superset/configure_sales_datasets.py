import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


SUPERSET_URL = os.environ.get("SUPERSET_URL", "http://localhost:8088")
DATABASE_NAME = "Sales Reporting PostgreSQL"
SCHEMA_NAME = os.environ.get("DBT_SCHEMA", "dbt_dev")


DATASETS = {
    "daily_sales_kpis": {
        "metrics": {
            "daily_revenue": "SUM(daily_revenue_amount)",
            "completed_orders": "SUM(completed_order_count)",
            "average_order_value": (
                "SUM(daily_revenue_amount) / "
                "NULLIF(SUM(completed_order_count), 0)"
            ),
            "daily_profit": (
                "CASE WHEN COUNT(daily_profit_amount) = COUNT(*) "
                "THEN SUM(daily_profit_amount) ELSE NULL END"
            ),
        },
    },
    "monthly_revenue_trend": {
        "time_column": "month_start",
        "metrics": {
            "monthly_revenue": "SUM(monthly_revenue_amount)",
            "completed_orders": "SUM(completed_order_count)",
            "average_monthly_revenue": "AVG(monthly_revenue_amount)",
        },
    },
    "product_performance_kpis": {
        "metrics": {
            "product_revenue": "SUM(total_revenue_amount)",
            "sold_quantity": "SUM(total_sold_quantity)",
            "product_orders": "SUM(completed_order_count)",
        },
    },
    "customer_sales_kpis": {
        "metrics": {
            "customer_revenue": "SUM(total_spent_amount)",
            "customer_orders": "SUM(completed_order_count)",
            "average_customer_spending": "AVG(total_spent_amount)",
        },
    },
    "sales_dashboard": {
        "time_column": "full_date",
        "metrics": {
            "dashboard_revenue": "SUM(realized_revenue_amount)",
            "dashboard_completed_orders": (
                "COUNT(DISTINCT CASE WHEN order_status = 'completed' "
                "THEN order_id END)"
            ),
            "dashboard_sold_quantity": (
                "SUM(CASE WHEN order_status = 'completed' "
                "THEN quantity ELSE 0 END)"
            ),
        },
    },
}


def request_json(method, endpoint, payload=None, token=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        f"{SUPERSET_URL}{endpoint}",
        data=data,
        headers=headers,
        method=method,
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8")
        raise RuntimeError(
            f"{method} {endpoint} failed: {error.code} - {details}"
        ) from error


def get_access_token():
    for attempt in range(30):
        try:
            response = request_json(
                "POST",
                "/api/v1/security/login",
                {
                    "username": os.environ["SUPERSET_ADMIN_USERNAME"],
                    "password": os.environ["SUPERSET_ADMIN_PASSWORD"],
                    "provider": "db",
                    "refresh": True,
                },
            )
            return response["access_token"]
        except (urllib.error.URLError, RuntimeError):
            if attempt == 29:
                raise
            time.sleep(2)


def get_all_records(endpoint, token):
    records = []
    page = 0

    while True:
        query = urllib.parse.urlencode(
            {"q": f"(page:{page},page_size:100)"}
        )
        response = request_json(
            "GET",
            f"{endpoint}?{query}",
            token=token,
        )

        records.extend(response["result"])

        if len(records) >= response["count"]:
            return records

        page += 1


def get_database_id(token):
    databases = get_all_records("/api/v1/database/", token)

    for database in databases:
        if database["database_name"] == DATABASE_NAME:
            return database["id"]

    raise RuntimeError(
        f"Database connection not found: {DATABASE_NAME}"
    )


def get_existing_datasets(token, database_id):
    datasets = get_all_records("/api/v1/dataset/", token)
    result = {}

    for dataset in datasets:
        database = dataset.get("database", {})

        if (
            dataset.get("schema") == SCHEMA_NAME
            and database.get("id") == database_id
        ):
            result[dataset["table_name"]] = dataset["id"]

    return result


def configure_dataset(
    token,
    database_id,
    existing_datasets,
    table_name,
    configuration,
):
    dataset_id = existing_datasets.get(table_name)

    if dataset_id is None:
        response = request_json(
            "POST",
            "/api/v1/dataset/",
            {
                "database": database_id,
                "schema": SCHEMA_NAME,
                "table_name": table_name,
            },
            token,
        )
        dataset_id = response["id"]
        print(f"Created dataset: {table_name}")
    else:
        print(f"Dataset already exists: {table_name}")

    response = request_json(
        "GET",
        f"/api/v1/dataset/{dataset_id}",
        token=token,
    )
    dataset = response["result"]

    metrics = {}

    for metric in dataset.get("metrics", []):
        name = metric["metric_name"]
        metrics[name] = {
            "metric_name": name,
            "expression": metric["expression"],
        }

        if metric.get("id") is not None:
            metrics[name]["id"] = metric["id"]

    for name, expression in configuration["metrics"].items():
        metric = metrics.get(name, {})
        metric["metric_name"] = name
        metric["expression"] = expression
        metrics[name] = metric

    payload = {"metrics": list(metrics.values())}

    if configuration.get("time_column"):
        payload["main_dttm_col"] = configuration["time_column"]

    if table_name == "sales_dashboard":
        payload["columns"] = []
        for column in dataset.get("columns", []):
            configured_column = {
                key: column[key]
                for key in (
                    "id",
                    "column_name",
                    "type",
                    "is_dttm",
                    "filterable",
                    "groupby",
                    "description",
                    "verbose_name",
                    "expression",
                    "extra",
                    "python_date_format",
                    "datetime_format",
                    "uuid",
                )
                if key in column
            }
            if column["column_name"] == "full_date":
                configured_column["is_dttm"] = True
            elif column["column_name"] == "category":
                configured_column["filterable"] = True
                configured_column["groupby"] = True
            payload["columns"].append(configured_column)

    request_json(
        "PUT",
        f"/api/v1/dataset/{dataset_id}",
        payload,
        token,
    )

    print(f"Configured {len(configuration['metrics'])} metrics: {table_name}")


def main():
    token = get_access_token()
    database_id = get_database_id(token)
    existing_datasets = get_existing_datasets(token, database_id)

    for table_name, configuration in DATASETS.items():
        configure_dataset(
            token,
            database_id,
            existing_datasets,
            table_name,
            configuration,
        )

    print("All sales datasets configured successfully.")


if __name__ == "__main__":
    main()
