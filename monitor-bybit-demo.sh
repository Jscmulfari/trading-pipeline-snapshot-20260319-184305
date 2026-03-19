#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
mkdir -p ./management
LOG_FILE="./management/bybit-monitor.log"
if ! node ./sync-bybit-open-positions.mjs | tee -a "$LOG_FILE"; then
  ./emit-event.sh critical_error '{"source":"sync-bybit-open-positions","message":"sync failed"}' >/dev/null || true
  exit 1
fi
if ! node ./manage-bybit-open-positions.mjs | tee -a "$LOG_FILE"; then
  ./emit-event.sh critical_error '{"source":"manage-bybit-open-positions","message":"management failed"}' >/dev/null || true
  exit 1
fi
