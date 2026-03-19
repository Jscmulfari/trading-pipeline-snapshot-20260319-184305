#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
printf '%s' '{"symbol":"BTCUSDT","tradeId":"evt-open-1"}' | ./emit-event.sh trade_opened
printf '%s' '{"symbol":"BTCUSDT","tradeId":"evt-close-1","closeReason":"CLOSE_TP"}' | ./emit-event.sh trade_closed
printf '%s' '{"symbol":"ETHUSDT","reason":"rr_below_threshold"}' | ./emit-event.sh trade_blocked
printf '%s' '{"source":"bybit-monitor","code":429}' | ./emit-event.sh rate_limit
printf '%s' '{"source":"trading-pipeline","message":"demo critical path test"}' | ./emit-event.sh critical_error
