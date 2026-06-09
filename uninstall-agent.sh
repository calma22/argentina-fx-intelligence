#!/usr/bin/env bash
set -euo pipefail
SERVICE_NAME="argentina-fx-agent"
sudo systemctl stop ${SERVICE_NAME} 2>/dev/null || true
sudo systemctl disable ${SERVICE_NAME} 2>/dev/null || true
sudo rm -f /etc/systemd/system/${SERVICE_NAME}.service
sudo systemctl daemon-reload
echo "Service ${SERVICE_NAME} removed."
