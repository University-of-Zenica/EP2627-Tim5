FROM apache/superset:6.0.0

USER root
RUN uv pip install --no-cache psycopg2-binary==2.9.11

COPY docker_config.py /app/superset_config.py
COPY superset_api.py /app/superset_api.py
COPY superset-init.sh /app/superset-init.sh
COPY configure_reporting_database.py /app/configure_reporting_database.py
COPY configure_sales_datasets.py /app/configure_sales_datasets.py
COPY configure_sales_dashboard.py /app/configure_sales_dashboard.py

ENV SUPERSET_CONFIG_PATH=/app/superset_config.py
USER superset
