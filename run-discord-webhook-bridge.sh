#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
if [ -f ./.discord-webhook.env ]; then
  set -a
  . ./.discord-webhook.env
  set +a
fi
python3 ./discord-webhook-bridge.py
