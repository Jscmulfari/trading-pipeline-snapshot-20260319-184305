#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
./emit-event.sh critical_error '{"test":true,"source":"ntfy-bridge-test","message":"test ntfy bridge event"}' >/dev/null
python3 ./notification-bridge.py >/dev/null
./run-ntfy-bridge.sh
