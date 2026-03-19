#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
./rotate-symbol.py >/tmp/trading-rotation-path.txt
./semi-auto-trigger-runner.sh
cat /tmp/trading-rotation-path.txt
