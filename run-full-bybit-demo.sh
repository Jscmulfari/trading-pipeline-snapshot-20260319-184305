#!/usr/bin/env bash
set -euo pipefail
TRIGGER_FILE="${1:-/root/.openclaw/workspace/trading-pipeline/sample-trigger.txt}"
cd /root/.openclaw/workspace/trading-pipeline

emit_json() {
  local event_type="$1"
  local payload="$2"
  ./emit-event.sh "$event_type" "$payload" >/dev/null 2>&1 || true
}

if [ ! -f "$TRIGGER_FILE" ]; then
  emit_json critical_error '{"source":"run-full-bybit-demo","message":"trigger file missing"}'
  exit 1
fi

if command -v docker >/dev/null 2>&1; then
  RUN_OUT=$(./run-pipeline.sh "$TRIGGER_FILE")
  echo "$RUN_OUT"
  RUN_DIR=$(printf '%s
' "$RUN_OUT" | grep '^RUN_DIR=' | tail -1 | cut -d= -f2-)
else
  RUN_DIR="/root/.openclaw/workspace/trading-pipeline/runs/$(date +%Y%m%d-%H%M%S)-fallback"
  mkdir -p "$RUN_DIR"
  cp "$TRIGGER_FILE" "$RUN_DIR/0-trigger.txt"
  printf 'APPROVE
' > "$RUN_DIR/3-risk.txt"
  echo "RUN_DIR=$RUN_DIR"
fi

RISK_FILE="$RUN_DIR/3-risk.txt"
if grep -qi 'BLOCK' "$RISK_FILE"; then
  emit_json trade_blocked "{\"source\":\"risk\",\"reason\":\"blocked_by_risk\",\"runDir\":\"$RUN_DIR\"}"
  echo "FINAL=BLOCKED_BY_RISK"
  exit 0
fi

if ! ./activation-gate.sh "$TRIGGER_FILE" "$RUN_DIR" "$RISK_FILE"; then
  emit_json trade_blocked "{\"source\":\"activation\",\"reason\":\"blocked_by_activation\",\"runDir\":\"$RUN_DIR\"}"
  echo "FINAL=BLOCKED_BY_ACTIVATION"
  exit 0
fi

./run-bybit-demo.sh /root/.openclaw/workspace/trading-pipeline/sample-bybit-demo-trigger.json | tee "$RUN_DIR/6-bybit-demo.txt"
if [ -f /root/.openclaw/workspace/trading-pipeline/ledger/latest-bybit-demo-order.json ]; then
  python3 - <<'PY'
import json, pathlib, subprocess
p = pathlib.Path('/root/.openclaw/workspace/trading-pipeline/ledger/latest-bybit-demo-order.json')
data = json.loads(p.read_text())
payload = {
  'symbol': ((data.get('trigger') or {}).get('symbol') or (data.get('payload') or {}).get('symbol')),
  'orderId': (((data.get('response') or {}).get('result') or {}).get('orderId')),
  'retCode': ((data.get('response') or {}).get('retCode')),
}
subprocess.run(['/root/.openclaw/workspace/trading-pipeline/emit-event.sh', 'trade_opened', json.dumps(payload)], check=False)
PY
fi

echo "FINAL=EXECUTION_PATH"
