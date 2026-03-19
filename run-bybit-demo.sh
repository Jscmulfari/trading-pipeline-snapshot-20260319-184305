#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
TRIGGER_FILE="${1:-./sample-bybit-demo-trigger.json}"
node ./bybit-demo.mjs --from-file "$TRIGGER_FILE"
