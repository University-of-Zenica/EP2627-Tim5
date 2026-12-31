import json
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "superset"))
import configure_sales_dashboard as dashboard
from configure_sales_datasets import DATASETS


class SalesDashboardTest(unittest.TestCase):
    def test_metrics_follow_filters_and_count_each_order_once(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE sales_dashboard (
                order_id INTEGER, order_status TEXT, full_date TEXT,
                category TEXT, quantity INTEGER, realized_revenue_amount REAL
            );
            INSERT INTO sales_dashboard VALUES
                (1, 'completed', '2025-01-01', 'A', 2, 30),
                (1, 'completed', '2025-01-01', 'B', 1, 20),
                (2, 'completed', '2025-01-01', 'A', 1, 10),
                (3, 'completed', '2025-01-02', 'A', 1, 90),
                (4, 'cancelled', '2025-01-03', 'A', 2, 0),
                (5, 'pending',   '2025-01-03', 'B', 1, 0);
        """)
        metrics = DATASETS["sales_dashboard"]["metrics"]
        query = f"""
            SELECT {metrics['dashboard_revenue']},
                   {metrics['dashboard_completed_orders']},
                   {metrics['dashboard_average_order_value']},
                   {metrics['dashboard_sold_quantity']}
            FROM sales_dashboard
        """
        self.assertEqual(db.execute(query).fetchone(), (150, 3, 50, 5))
        filtered = query + " WHERE category = 'A' AND full_date = '2025-01-01'"
        self.assertEqual(db.execute(filtered).fetchone(), (40, 2, 20, 3))
        no_sales = query + " WHERE full_date = '2025-01-03'"
        self.assertEqual(db.execute(no_sales).fetchone(), (0, 0, None, 0))

    def test_trends_use_the_same_metrics_as_cards(self):
        cards = set()
        monthly = set()
        for chart in dashboard.CHARTS:
            params = json.loads(dashboard.chart_params(chart, 42))
            self.assertEqual(params["datasource"], "42__table")
            self.assertEqual(params["granularity_sqla"], "full_date")
            if chart["viz_type"] == "big_number_total":
                cards.add(params["metric"])
            if params.get("time_grain_sqla") == "P1M":
                self.assertEqual(params["x_axis"], "full_date")
                monthly.update(params["metrics"])
        self.assertEqual(cards, set(DATASETS["sales_dashboard"]["metrics"]))
        self.assertEqual(monthly, cards - {"dashboard_sold_quantity"})

    def test_first_run_links_every_chart_and_scopes_both_filters(self):
        api = Mock()
        api.get_all_records.return_value = []
        api.request.return_value = {"id": 7}
        ids = {chart["name"]: i for i, chart in enumerate(dashboard.CHARTS, 1)}
        dashboard.configure_dashboard(api, 42, ids)
        method, endpoint, payload = api.request.call_args.args
        self.assertEqual((method, endpoint), ("PUT", "/api/v1/dashboard/7"))
        metadata = json.loads(payload["json_metadata"])
        layout = metadata["positions"]
        linked = []
        for row in layout["GRID_ID"]["children"]:
            charts = [layout[key]["meta"] for key in layout[row]["children"]]
            self.assertEqual(sum(chart["width"] for chart in charts), 12)
            linked.extend(chart["chartId"] for chart in charts)
        self.assertCountEqual(linked, ids.values())
        filters = metadata["native_filter_configuration"]
        self.assertEqual({f["filterType"] for f in filters}, {"filter_time", "filter_select"})
        for item in filters:
            self.assertEqual(item["scope"], {"rootPath": ["ROOT_ID"], "excluded": []})
            self.assertFalse(item["controlValues"]["enableEmptyFilter"])
