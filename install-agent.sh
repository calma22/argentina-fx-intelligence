#!/usr/bin/env bash
# Argentina FX Intelligence — Linux/VM Agent Installer (systemd)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SERVICE_NAME="argentina-fx-agent"
CONFIG_PATH="$ROOT/config.json"

echo "========================================"
echo " Argentina FX Intelligence — Installer"
echo "========================================"

# --- Dependencies ---
if command -v apt-get &>/dev/null; then
    sudo apt-get update -qq
    sudo apt-get install -y python3 python3-venv python3-pip postgresql postgresql-contrib curl
elif command -v yum &>/dev/null; then
    sudo yum install -y python3 python3-pip postgresql-server postgresql
    sudo postgresql-setup initdb 2>/dev/null || true
fi

sudo systemctl enable postgresql
sudo systemctl start postgresql

# Create DB user and database
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='argfx'" | grep -q 1 || \
    sudo -u postgres createuser argfx 2>/dev/null || true
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='argentina_fx'" | grep -q 1 || \
    sudo -u postgres createdb -O argfx argentina_fx

# --- Config ---
if [ ! -f "$CONFIG_PATH" ]; then
    cp "$ROOT/config.example.json" "$CONFIG_PATH"
    echo "[!] Created config.json — edit with your API keys and Telegram"
fi

# --- Python venv ---
cd "$ROOT/backend"
python3 -m venv venv
./venv/bin/pip install -q -r requirements.txt

# --- systemd service ---
sudo tee /etc/systemd/system/${SERVICE_NAME}.service > /dev/null <<EOF
[Unit]
Description=Argentina FX Intelligence Agent
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$ROOT/backend
Environment=DATABASE_URL=postgresql://argfx@localhost:5432/argentina_fx
Environment=ARGFX_CONFIG=$CONFIG_PATH
ExecStart=$ROOT/backend/venv/bin/python $ROOT/agent/runner.py
Restart=always
RestartSec=10
StandardOutput=append:$ROOT/logs/service.log
StandardError=append:$ROOT/logs/service.log

[Install]
WantedBy=multi-user.target
EOF

mkdir -p "$ROOT/logs"
sudo systemctl daemon-reload
sudo systemctl enable ${SERVICE_NAME}
sudo systemctl restart ${SERVICE_NAME}

sleep 5
if curl -sf http://127.0.0.1:8000/health > /dev/null; then
    echo "[OK] Agent running"
else
    echo "[!] Service started — check: journalctl -u ${SERVICE_NAME} -f"
fi

echo ""
echo "========================================"
echo " Installation complete!"
echo " Config:  $CONFIG_PATH"
echo " Logs:    $ROOT/logs/"
echo " API:     http://localhost:8000/docs"
echo ""
echo " Commands:"
echo "   sudo systemctl status ${SERVICE_NAME}"
echo "   sudo systemctl restart ${SERVICE_NAME}"
echo "   sudo journalctl -u ${SERVICE_NAME} -f"
echo "========================================"
