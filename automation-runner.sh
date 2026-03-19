#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
TRIGGER_FILE="${1:-./sample-trigger-valid-rr.txt}"
LOG_DIR="./automation"
mkdir -p "$LOG_DIR"
STAMP=$(date +%Y%m%d-%H%M%S)
LOG_FILE="$LOG_DIR/automation-$STAMP.log"
./run-full-bybit-demo.sh "$TRIGGER_FILE" | tee "$LOG_FILE"
echo "$LOG_FILE"
