#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
if [ -f ./.ntfy-bridge.env ]; then
  set -a
  . ./.ntfy-bridge.env
  set +a
fi
python3 ./ntfy-bridge.py
