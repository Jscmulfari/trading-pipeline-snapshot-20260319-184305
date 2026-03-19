#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
LINES="${1:-20}"
tail -n "$LINES" ./notifications/outbox.jsonl
