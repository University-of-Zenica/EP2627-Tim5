import json
import uuid

from configure_sales_datasets import get_existing_datasets
from superset_api import SCHEMA_NAME, SupersetAPI


DASHBOARD_TITLE = "Sales Overview"
DASHBOARD_SLUG = "sales-overview"
MONEY_FORMAT = ",.2f"
INTEGER_FORMAT = ",.0f"


def kpi_card(name, metric, unit):
    return {
        "name": name,
        "viz_type": "big_number_total",
        "params": {
            "metric": metric,
            "subtitle": unit,
            "header_font_size": 0.5,
            "subtitle_font_size": 0.2,
            "y_axis_format": MONEY_FORMAT if unit == "BAM" else INTEGER_FORMAT,
        },
    }


def sales_trend(name, metric, axis_title, grain="P1M"):
    monthly = grain == "P1M"
    average = metric == "dashboard_average_order_value"
    orders = metric == "dashboard_completed_orders"
    return {
        "name": name,
        "viz_type": "echarts_timeseries_bar" if orders else "echarts_timeseries_line",
        "params": {
            "x_axis": "full_date",
            "time_grain_sqla": grain,
            "metrics": [metric],
            "groupby": [],
            "row_limit": 10000,
            "show_legend": False,
            "rich_tooltip": True,
            "markerEnabled": monthly and not orders,
            "x_axis_time_format": "%b %Y" if monthly else "smart_date",
            "tooltipTimeFormat": "%b %Y" if monthly else "%d %b %Y",
            "y_axis_format": "SMART_NUMBER" if orders else INTEGER_FORMAT,
            "tooltipValuesFormat": INTEGER_FORMAT if orders else MONEY_FORMAT,
            "y_axis_title": axis_title,
            "y_axis_title_margin": 50,
            # Use month starts to match DATE_TRUNC. A missing average is undefined.
            "resample_rule": "MS" if monthly else "1D",
            "resample_method": "asfreq" if average else "zerofill",
        },
    }


def revenue_breakdown(name, dimension, limit):
    return {
        "name": name,
        "viz_type": "echarts_timeseries_bar",
        "params": {
            "x_axis": dimension,
            "groupby": [],
            "metrics": ["dashboard_revenue"],
            "row_limit": limit,
            "sort_by_metric": True,
            "order_desc": True,
            "x_axis_sort": "dashboard_revenue",
            "x_axis_sort_asc": True,
            "orientation": "horizontal",
            "show_legend": False,
            "y_axis_format": INTEGER_FORMAT,
            "tooltipValuesFormat": MONEY_FORMAT,
            "y_axis_title": "BAM",
        },
    }


CHART_ROWS = (
    (
        kpi_card("Total Revenue", "dashboard_revenue", "BAM"),
        kpi_card("Completed Orders", "dashboard_completed_orders", "orders"),
        kpi_card("Average Order Value", "dashboard_average_order_value", "BAM"),
        kpi_card("Units Sold", "dashboard_sold_quantity", "units"),
    ),
    (
        sales_trend("Monthly Revenue", "dashboard_revenue", "BAM"),
        sales_trend("Monthly Completed Orders", "dashboard_completed_orders", "Orders"),
    ),
    (
        sales_trend("Monthly Average Order Value", "dashboard_average_order_value", "BAM"),
        sales_trend("Sales Revenue", "dashboard_revenue", "Daily revenue (BAM)", "P1D"),
    ),
    (
        revenue_breakdown("Revenue by Category", "category", 100),
        revenue_breakdown("Top Products by Revenue", "product_name", 10),
    ),
)
CHARTS = tuple(chart for row in CHART_ROWS for chart in row)


def get_dataset_id(api):
    datasets = get_existing_datasets(api, api.get_database_id())
    if "sales_dashboard" not in datasets:
        raise RuntimeError(
            f"Dataset not found: {SCHEMA_NAME}.sales_dashboard; "
            "build dbt models before configuring Superset"
        )
    return datasets["sales_dashboard"]


def chart_params(configuration, dataset_id):
    params = dict(configuration["params"])
    params.update(
        {
            "datasource": f"{dataset_id}__table",
            "viz_type": configuration["viz_type"],
            "granularity_sqla": "full_date",
            "time_range": "No filter",
            "adhoc_filters": [
                {
                    "clause": "WHERE",
                    "expressionType": "SIMPLE",
                    "subject": "full_date",
                    "operator": "TEMPORAL_RANGE",
                    "comparator": "No filter",
                },
            ],
        }
    )
    return json.dumps(params)


def configure_charts(api, dataset_id):
    existing_charts = api.get_all_records("/api/v1/chart/")
    charts_by_name = {
        chart["slice_name"]: chart
        for chart in existing_charts
        if chart.get("datasource_id") == dataset_id
        and chart.get("datasource_type") == "table"
    }

    configured = {}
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
            api.request(
                "PUT",
                f"/api/v1/chart/{chart_id}",
                payload,
            )
        else:
            response = api.request(
                "POST",
                "/api/v1/chart/",
                payload,
            )
            chart_id = response["id"]
        configured[name] = chart_id

    return configured


def dashboard_layout(chart_ids):
    layout = {
        "DASHBOARD_VERSION_KEY": "v2",
        "HEADER_ID": {
            "id": "HEADER_ID",
            "type": "HEADER",
            "meta": {"text": DASHBOARD_TITLE},
        },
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

    for row_index, chart_row in enumerate(CHART_ROWS):
        row_id = f"ROW-{row_index + 1}"
        layout["GRID_ID"]["children"].append(row_id)
        layout[row_id] = {
            "id": row_id,
            "type": "ROW",
            "children": [],
            "parents": ["ROOT_ID", "GRID_ID"],
            "meta": {"background": "BACKGROUND_TRANSPARENT"},
        }
        for chart in chart_row:
            chart_id = chart_ids[chart["name"]]
            component_id = f"CHART-{chart_id}"
            layout[row_id]["children"].append(component_id)
            layout[component_id] = {
                "id": component_id,
                "type": "CHART",
                "children": [],
                "parents": ["ROOT_ID", "GRID_ID", row_id],
                "meta": {
                    "chartId": chart_id,
                    "sliceName": chart["name"],
                    "width": 12 // len(chart_row),
                    "height": 18 if chart["viz_type"] == "big_number_total" else 40,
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
            "controlValues": {"enableEmptyFilter": False},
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
                "enableEmptyFilter": False,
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


def configure_dashboard(api, dataset_id, chart_ids):
    dashboards = api.get_all_records("/api/v1/dashboard/")
    dashboard = next(
        (
            item
            for item in dashboards
            if item.get("slug") == DASHBOARD_SLUG
            or item.get("dashboard_title") == DASHBOARD_TITLE
        ),
        None,
    )
    identity = {"dashboard_title": DASHBOARD_TITLE, "slug": DASHBOARD_SLUG}
    if dashboard is None:
        dashboard = api.request("POST", "/api/v1/dashboard/", identity)

    # Superset links charts to a dashboard from json_metadata.positions on PUT.
    layout = dashboard_layout(chart_ids)
    metadata = {
        "positions": layout,
        "color_scheme": "supersetColors",
        "label_colors": {
            "dashboard_revenue": "#146C94",
            "dashboard_completed_orders": "#087F70",
            "dashboard_average_order_value": "#8057AD",
        },
        "native_filter_configuration": native_filters(dataset_id),
    }
    api.request(
        "PUT",
        f"/api/v1/dashboard/{dashboard['id']}",
        {
            **identity,
            "published": True,
            "position_json": json.dumps(layout),
            "json_metadata": json.dumps(metadata),
        },
    )
    print(f"Configured dashboard: {DASHBOARD_TITLE}")


def main():
    api = SupersetAPI()
    dataset_id = get_dataset_id(api)
    chart_ids = configure_charts(api, dataset_id)
    configure_dashboard(api, dataset_id, chart_ids)
    print("Sales dashboard configured successfully.")


if __name__ == "__main__":
    main()
