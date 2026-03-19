#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
./emit-event.sh critical_error '{"test":true,"source":"discord-webhook-bridge-test","message":"real webhook delivery test"}' >/dev/null
./run-discord-webhook-bridge.sh
