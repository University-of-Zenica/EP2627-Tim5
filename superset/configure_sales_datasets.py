from superset_api import SCHEMA_NAME, SupersetAPI


DASHBOARD_REVENUE = "SUM(realized_revenue_amount)"
DASHBOARD_ORDERS = "COUNT(DISTINCT CASE WHEN order_status = 'completed' THEN order_id END)"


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
            "dashboard_revenue": DASHBOARD_REVENUE,
            "dashboard_completed_orders": DASHBOARD_ORDERS,
            "dashboard_average_order_value": (
                f"{DASHBOARD_REVENUE} / NULLIF({DASHBOARD_ORDERS}, 0)"
            ),
            "dashboard_sold_quantity": (
                "SUM(CASE WHEN order_status = 'completed' "
                "THEN quantity ELSE 0 END)"
            ),
        },
    },
}


def get_existing_datasets(api, database_id):
    datasets = api.get_all_records("/api/v1/dataset/")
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
    api,
    database_id,
    existing_datasets,
    table_name,
    configuration,
):
    dataset_id = existing_datasets.get(table_name)

    if dataset_id is None:
        response = api.request(
            "POST",
            "/api/v1/dataset/",
            {
                "database": database_id,
                "schema": SCHEMA_NAME,
                "table_name": table_name,
            },
        )
        dataset_id = response["id"]
        print(f"Created dataset: {table_name}")
    else:
        print(f"Dataset already exists: {table_name}")

    response = api.request(
        "GET",
        f"/api/v1/dataset/{dataset_id}",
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

    api.request(
        "PUT",
        f"/api/v1/dataset/{dataset_id}",
        payload,
    )

    print(f"Configured {len(configuration['metrics'])} metrics: {table_name}")


def main():
    api = SupersetAPI()
    database_id = api.get_database_id()
    existing_datasets = get_existing_datasets(api, database_id)

    for table_name, configuration in DATASETS.items():
        configure_dataset(
            api,
            database_id,
            existing_datasets,
            table_name,
            configuration,
        )

    print("All sales datasets configured successfully.")


if __name__ == "__main__":
    main()
