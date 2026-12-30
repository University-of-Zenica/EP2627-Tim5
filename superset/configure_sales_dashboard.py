import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


SUPERSET_URL = os.environ.get("SUPERSET_URL", "http://localhost:8088")
DATABASE_NAME = "Sales Reporting PostgreSQL"
SCHEMA_NAME = os.environ.get("DBT_SCHEMA", "dbt_dev")
DASHBOARD_TITLE = "Sales Overview"
DASHBOARD_SLUG = "sales-overview"


CHARTS = (
    {
        "name": "Total Revenue",
        "viz_type": "big_number_total",
        "params": {
            "metric": "dashboard_revenue",
            "subheader": "BAM",
            "y_axis_format": "SMART_NUMBER",
            "time_range": "No filter",
        },
    },
    {
        "name": "Completed Orders",
        "viz_type": "big_number_total",
        "params": {
            "metric": "dashboard_completed_orders",
            "subheader": "completed orders",
            "y_axis_format": "SMART_NUMBER",
            "time_range": "No filter",
        },
    },
    {
        "name": "Units Sold",
        "viz_type": "big_number_total",
        "params": {
            "metric": "dashboard_sold_quantity",
            "subheader": "units",
            "y_axis_format": "SMART_NUMBER",
            "time_range": "No filter",
        },
    },
    {
        "name": "Sales Revenue",
        "viz_type": "echarts_timeseries_line",
        "params": {
            "x_axis": "full_date",
            "time_grain_sqla": "P1D",
            "time_range": "No filter",
            "metrics": ["dashboard_revenue"],
            "row_limit": 10000,
            "show_legend": True,
            "rich_tooltip": True,
            "y_axis_format": "SMART_NUMBER",
        },
    },
    {
        "name": "Revenue by Category",
        "viz_type": "echarts_bar",
        "params": {
            "groupby": ["category"],
            "metrics": ["dashboard_revenue"],
            "row_limit": 100,
            "sort_by_metric": True,
            "order_desc": True,
            "y_axis_format": "SMART_NUMBER",
        },
    },
    {
        "name": "Top Products by Revenue",
        "viz_type": "echarts_bar",
        "params": {
            "groupby": ["product_name"],
            "metrics": ["dashboard_revenue"],
            "row_limit": 10,
            "sort_by_metric": True,
            "order_desc": True,
            "y_axis_format": "SMART_NUMBER",
        },
    },
)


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
        query = urllib.parse.urlencode({"q": f"(page:{page},page_size:100)"})
        response = request_json(
            "GET",
            f"{endpoint}?{query}",
            token=token,
        )
        records.extend(response["result"])
        if len(records) >= response["count"]:
            return records
        page += 1


def get_dataset_id(token):
    databases = get_all_records("/api/v1/database/", token)
    database_id = next(
        (
            database["id"]
            for database in databases
            if database["database_name"] == DATABASE_NAME
        ),
        None,
    )
    if database_id is None:
        raise RuntimeError(f"Database connection not found: {DATABASE_NAME}")

    datasets = get_all_records("/api/v1/dataset/", token)
    for dataset in datasets:
        database = dataset.get("database", {})
        if (
            dataset.get("schema") == SCHEMA_NAME
            and dataset.get("table_name") == "sales_dashboard"
            and database.get("id") == database_id
        ):
            return dataset["id"]

    raise RuntimeError(
        "Dataset not found: "
        f"{SCHEMA_NAME}.sales_dashboard; build dbt models before configuring Superset"
    )


def chart_params(configuration, dataset_id):
    params = dict(configuration["params"])
    params.update(
        {
            "datasource": f"{dataset_id}__table",
            "viz_type": configuration["viz_type"],
            "adhoc_filters": [],
        }
    )
    return json.dumps(params)


def configure_charts(token, dataset_id):
    existing_charts = get_all_records("/api/v1/chart/", token)
    charts_by_name = {
        chart["slice_name"]: chart
        for chart in existing_charts
        if chart.get("datasource_id") == dataset_id
        and chart.get("datasource_type") == "table"
    }

    configured = []
    for configuration in CHARTS:
        name = configuration["name"]
        payload = {
            "slice_name": name,
            "viz_type": configuration["viz_type"],
            "datasource_id": dataset_id,
            "datasource_type": "table",
            "params": chart_params(configuration, dataset_id),
        }
        existing = charts_by_name.get(name)
        if existing:
            chart_id = existing["id"]
            request_json(
                "PUT",
                f"/api/v1/chart/{chart_id}",
                payload,
                token,
            )
        else:
            response = request_json(
                "POST",
                "/api/v1/chart/",
                payload,
                token,
            )
            chart_id = response["id"]
        configured.append(chart_id)

    return configured


def dashboard_layout(chart_ids):
    rows = (chart_ids[0:3], chart_ids[3:4], chart_ids[4:6])
    layout = {
        "ROOT_ID": {
            "id": "ROOT_ID",
            "type": "ROOT",
            "children": ["GRID_ID"],
            "parents": [],
            "meta": {},
        },
        "GRID_ID": {
            "id": "GRID_ID",
            "type": "GRID",
            "children": [],
            "parents": ["ROOT_ID"],
            "meta": {},
        },
    }
    widths = (4, 12, 6)

    for row_index, chart_row in enumerate(rows):
        row_id = f"ROW-{row_index + 1}"
        layout["GRID_ID"]["children"].append(row_id)
        layout[row_id] = {
            "id": row_id,
            "type": "ROW",
            "children": [],
            "parents": ["ROOT_ID", "GRID_ID"],
            "meta": {"background": "BACKGROUND_TRANSPARENT"},
        }
        width = widths[row_index]
        for chart_id in chart_row:
            component_id = f"CHART-{chart_id}"
            layout[row_id]["children"].append(component_id)
            layout[component_id] = {
                "id": component_id,
                "type": "CHART",
                "children": [],
                "parents": ["ROOT_ID", "GRID_ID", row_id],
                "meta": {
                    "chartId": chart_id,
                    "width": width,
                    "height": 50,
                },
            }
    return layout


def native_filters(dataset_id):
    date_filter_id = (
        f"NATIVE_FILTER-{uuid.uuid5(uuid.NAMESPACE_URL, DASHBOARD_SLUG + '/date')}"
    )
    category_filter_id = (
        f"NATIVE_FILTER-{uuid.uuid5(uuid.NAMESPACE_URL, DASHBOARD_SLUG + '/category')}"
    )
    filters = [
        {
            "id": date_filter_id,
            "controlValues": {"enableEmptyFilter": True},
            "name": "Date range",
            "filterType": "filter_time",
            "targets": [
                {"datasetId": dataset_id, "column": {"name": "full_date"}}
            ],
            "defaultDataMask": {
                "extraFormData": {"time_range": "No filter"},
                "filterState": {"value": "No filter", "label": "No filter"},
                "ownState": {},
            },
            "cascadeParentIds": [],
            "scope": {"rootPath": ["ROOT_ID"], "excluded": []},
            "type": "NATIVE_FILTER",
        },
        {
            "id": category_filter_id,
            "controlValues": {
                "enableEmptyFilter": True,
                "defaultToFirstItem": False,
                "multiSelect": True,
                "searchAllOptions": False,
                "inverseSelection": False,
            },
            "name": "Product category",
            "filterType": "filter_select",
            "targets": [
                {"datasetId": dataset_id, "column": {"name": "category"}}
            ],
            "defaultDataMask": {
                "extraFormData": {"filters": []},
                "filterState": {"value": None, "label": None},
                "ownState": {},
            },
            "cascadeParentIds": [],
            "scope": {"rootPath": ["ROOT_ID"], "excluded": []},
            "type": "NATIVE_FILTER",
        },
    ]
    return filters


def configure_dashboard(token, dataset_id, chart_ids):
    dashboards = get_all_records("/api/v1/dashboard/", token)
    dashboard = next(
        (
            item
            for item in dashboards
            if item.get("slug") == DASHBOARD_SLUG
            or item.get("dashboard_title") == DASHBOARD_TITLE
        ),
        None,
    )
    position_json = json.dumps(dashboard_layout(chart_ids))
    json_metadata = json.dumps(
        {
            "timed_refresh_immune_slices": [],
            "filter_scopes": {},
            "expanded_slices": {},
            "refresh_frequency": 0,
            "default_filters": "{}",
            "color_scheme": "supersetColors",
            "label_colors": {},
            "shared_label_colors": {},
            "chart_configuration": {},
            "native_filter_configuration": native_filters(dataset_id),
        }
    )
    payload = {
        "dashboard_title": DASHBOARD_TITLE,
        "slug": DASHBOARD_SLUG,
        "published": True,
        "position_json": position_json,
        "json_metadata": json_metadata,
    }

    if dashboard is None:
        response = request_json(
            "POST",
            "/api/v1/dashboard/",
            payload,
            token,
        )
        dashboard_id = response["id"]
    else:
        dashboard_id = dashboard["id"]
        request_json(
            "PUT",
            f"/api/v1/dashboard/{dashboard_id}",
            payload,
            token,
        )
    print(f"Configured dashboard: {DASHBOARD_TITLE}")


def main():
    token = get_access_token()
    dataset_id = get_dataset_id(token)
    chart_ids = configure_charts(token, dataset_id)
    configure_dashboard(token, dataset_id, chart_ids)
    print("Sales dashboard configured successfully.")


if __name__ == "__main__":
    main()
