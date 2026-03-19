#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
EVENT_TYPE="${1:-}"
PAYLOAD="${2:-}"
if [ -z "$PAYLOAD" ] && [ ! -t 0 ]; then
  PAYLOAD="$(cat)"
fi
if [ -z "$PAYLOAD" ]; then
  PAYLOAD='{}'
fi
python3 ./event-sink.py "$EVENT_TYPE" "$PAYLOAD"
