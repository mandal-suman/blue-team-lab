#!/usr/bin/env bash

# =============================================================================
# teardown_elastic.sh

# Purpose:
# Gracefully stop and remove the Elastic Stack deployment.

# Components:
# - Elasticsearch
# - Kibana
# - Logstash
# - Fleet Server

# Default Behaviour:
# - Stops containers
# - Removes containers
# - Removes orphaned containers
# - PRESERVES DATA VOLUMES

# Optional:
# ./teardown_elastic.sh --purge

# Removes:
# - Containers
# - Networks
# - Volumes
# =============================================================================

set -euo pipefail

COMPOSE_FILE="docker-compose.yml"

echo ""
echo "================================================="
echo " Detection Engineering Lab - Elastic Teardown"
echo "================================================="
echo ""

# -----------------------------------------------------------------------------
# Verify Docker
# -----------------------------------------------------------------------------

if ! command -v docker >/dev/null 2>&1; then
echo "[ERROR] Docker is not installed."
exit 1
fi

if ! docker info >/dev/null 2>&1; then
echo "[ERROR] Docker daemon is not running."
exit 1
fi

# -----------------------------------------------------------------------------
# Verify Compose File
# -----------------------------------------------------------------------------

if [[ ! -f "$COMPOSE_FILE" ]]; then
echo "[ERROR] Missing file: $COMPOSE_FILE"
exit 1
fi

# -----------------------------------------------------------------------------
# Purge Mode
# -----------------------------------------------------------------------------

PURGE_MODE=false

if [[ "${1:-}" == "--purge" ]]; then
PURGE_MODE=true
fi

# -----------------------------------------------------------------------------
# Show Running Containers
# -----------------------------------------------------------------------------

echo ""
echo "[+] Current Elastic Containers"
echo ""

docker ps -a --format "table {{.Names}}\t{{.Status}}"

echo ""

# -----------------------------------------------------------------------------
# Standard Teardown
# -----------------------------------------------------------------------------

if [[ "$PURGE_MODE" == false ]]; then

```
echo "[+] Stopping containers..."
echo "[+] Data volumes will be preserved."
echo ""

docker compose \
    -f "$COMPOSE_FILE" \
    down \
    --remove-orphans

echo ""
echo "[OK] Stack stopped successfully."
echo "[OK] Persistent data retained."
echo ""

exit 0
```

fi

# -----------------------------------------------------------------------------
# Purge Confirmation
# -----------------------------------------------------------------------------

echo ""
echo "================================================="
echo " WARNING"
echo "================================================="
echo ""
echo "PURGE MODE ENABLED"
echo ""
echo "This will permanently remove:"
echo ""
echo " - Containers"
echo " - Networks"
echo " - Docker Volumes"
echo " - Elasticsearch Data"
echo " - Kibana Data"
echo " - Logstash Data"
echo ""
echo "This operation CANNOT be undone."
echo ""

read -rp "Type DELETE to continue: " CONFIRM

if [[ "$CONFIRM" != "DELETE" ]]; then
echo ""
echo "[ABORTED]"
exit 1
fi

# -----------------------------------------------------------------------------
# Full Purge
# -----------------------------------------------------------------------------

echo ""
echo "[+] Removing stack and volumes..."
echo ""

docker compose 
-f "$COMPOSE_FILE" 
down 
--volumes 
--remove-orphans

echo ""
echo "[OK] Elastic Stack fully removed."
echo "[OK] Volumes destroyed."
echo ""

docker volume ls

echo ""
echo "================================================="
echo " Teardown Complete"
echo "================================================="
echo ""
