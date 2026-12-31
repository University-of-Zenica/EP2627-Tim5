"""Authenticated Superset API session shared by the provisioning scripts."""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


DATABASE_NAME = "Sales Reporting PostgreSQL"
SCHEMA_NAME = os.environ.get("DBT_SCHEMA", "dbt_dev")


class SupersetAPI:
    def __init__(self):
        self.url = os.environ.get("SUPERSET_URL", "http://localhost:8088").rstrip("/")
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        self.headers = {"Content-Type": "application/json"}
        for attempt in range(30):
            try:
                login = self.request(
                    "POST",
                    "/api/v1/security/login",
                    {
                        "username": os.environ["SUPERSET_ADMIN_USERNAME"],
                        "password": os.environ["SUPERSET_ADMIN_PASSWORD"],
                        "provider": "db",
                    },
                )
                break
            except urllib.error.URLError:
                if attempt == 29:
                    raise
                time.sleep(2)

        self.headers["Authorization"] = "Bearer " + login["access_token"]
        # Superset checks both the CSRF header and its matching session cookie.
        csrf = self.request("GET", "/api/v1/security/csrf_token/")
        self.headers["X-CSRFToken"] = csrf["result"]

    def request(self, method, endpoint, payload=None):
        request = urllib.request.Request(
            self.url + endpoint,
            data=json.dumps(payload).encode("utf-8") if payload is not None else None,
            headers=self.headers,
            method=method,
        )
        try:
            with self.opener.open(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            message = f"{method} {endpoint} failed: {error.code}"
            if not endpoint.startswith(("/api/v1/database/", "/api/v1/security/")):
                message += " - " + error.read().decode("utf-8")
            raise RuntimeError(message) from error

    def get_all_records(self, endpoint):
        records = []
        page = 0
        while True:
            query = urllib.parse.urlencode({"q": f"(page:{page},page_size:100)"})
            response = self.request("GET", f"{endpoint}?{query}")
            records.extend(response["result"])
            if len(records) >= response["count"] or not response["result"]:
                return records
            page += 1

    def get_database_id(self):
        for database in self.get_all_records("/api/v1/database/"):
            if database["database_name"] == DATABASE_NAME:
                return database["id"]
        raise RuntimeError(f"Database connection not found: {DATABASE_NAME}")
