#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
node ./sync-bybit-open-positions.mjs
