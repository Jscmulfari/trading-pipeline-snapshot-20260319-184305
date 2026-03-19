#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
python3 ./pnl-balance-report.py >/dev/null
python3 - <<'PY'
import json, subprocess, pathlib
report = json.loads(pathlib.Path('./reports/balance-pnl-report.json').read_text())
payload = {
  'report': True,
  'type': report['reportType'],
  'currentBalance': report['currentBalance'],
  'realizedPnlTotal': report['realizedPnlTotal'],
  'previousDayPnl': report['previousDayPnl'],
  'trackedTrades': report['trackedTrades'],
  'wins': report['wins'],
  'losses': report['losses'],
  'winRate': report['winRate']
}
subprocess.run(['/root/.openclaw/workspace/trading-pipeline/emit-event.sh', 'trade_closed', json.dumps(payload)], check=True)
PY
python3 ./notification-bridge.py >/dev/null
./run-ntfy-bridge.sh
