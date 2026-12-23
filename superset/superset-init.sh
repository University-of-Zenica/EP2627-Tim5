#!/bin/sh
set -eu

mkdir -p "$SUPERSET_HOME"

superset db upgrade

if [ ! -f "$SUPERSET_HOME/.initialized" ]; then
    superset fab create-admin \
        --username "$SUPERSET_ADMIN_USERNAME" \
        --firstname Superset \
        --lastname Admin \
        --email "$SUPERSET_ADMIN_EMAIL" \
        --password "$SUPERSET_ADMIN_PASSWORD"
    touch "$SUPERSET_HOME/.initialized"
fi

superset init
