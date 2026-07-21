#!/usr/bin/env bash

# =============================================================================
# start_elastic.sh

# Purpose:
# Bootstrap and start the Elastic Stack deployment used by the
# Detection Engineering Lab.

# Components:
# - Elasticsearch
# - Kibana
# - Logstash
# - Fleet Server (optional)

# Usage:
# chmod +x start_elastic.sh
# ./start_elastic.sh
# =============================================================================

set -euo pipefail

COMPOSE_FILE="docker-compose.yml"
SETUP_FILE="docker-compose.setup.yml"
ENV_FILE=".env"

echo ""
echo "================================================="
echo " Detection Engineering Lab - Elastic Bootstrap"
echo "================================================="
echo ""

# -----------------------------------------------------------------------------
# Verify Docker
# -----------------------------------------------------------------------------

if ! command -v docker >/dev/null 2>&1; then
echo "[ERROR] Docker is not installed."
exit 1
fi

echo "[OK] Docker binary detected."

# -----------------------------------------------------------------------------
# Verify Docker Daemon
# -----------------------------------------------------------------------------

if ! docker info >/dev/null 2>&1; then
echo "[ERROR] Docker daemon is not running."
echo "Start Docker and try again."
exit 1
fi

echo "[OK] Docker daemon is running."

# -----------------------------------------------------------------------------
# Verify Required Files
# -----------------------------------------------------------------------------

for file in "$COMPOSE_FILE" "$SETUP_FILE" "$ENV_FILE"
do
if [[ ! -f "$file" ]]; then
echo "[ERROR] Missing required file: $file"
exit 1
fi
done

echo "[OK] Configuration files verified."

# -----------------------------------------------------------------------------
# Bootstrap Certificates & Credentials
# -----------------------------------------------------------------------------

echo ""
echo "[+] Starting setup phase..."
echo ""

docker compose 
-f "$SETUP_FILE" 
run --rm setup

echo ""
echo "[OK] Setup phase completed."
echo ""

# -----------------------------------------------------------------------------
# Deploy Core Stack
# -----------------------------------------------------------------------------

echo "[+] Starting Elastic Stack..."

docker compose 
-f "$COMPOSE_FILE" 
up -d

echo ""
echo "[OK] Containers launched."
echo ""

# -----------------------------------------------------------------------------
# Wait For Services
# -----------------------------------------------------------------------------

echo "[+] Waiting for services to stabilize..."
sleep 15

# -----------------------------------------------------------------------------
# Container Status
# -----------------------------------------------------------------------------

echo ""
echo "=============================="
echo " Container Status"
echo "=============================="
echo ""

docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# -----------------------------------------------------------------------------
# Cluster Health
# -----------------------------------------------------------------------------

echo ""
echo "=============================="
echo " Elasticsearch Health"
echo "=============================="
echo ""

ELASTIC_PASSWORD=$(grep '^ELASTIC_PASSWORD=' .env | cut -d '=' -f2)

curl -s -k 
-u "elastic:${ELASTIC_PASSWORD}" 
https://localhost:9200/_cluster/health 
| grep -E '"status"|"number_of_nodes"'

echo ""
echo "================================================="
echo " Elastic Stack Started Successfully"
echo "================================================="
echo ""
echo "Kibana URL:"
echo "http://localhost:5601"
echo ""
echo "Elasticsearch URL:"
echo "https://localhost:9200"
echo ""
echo "Verify services:"
echo "docker ps"
echo ""
