#!/usr/bin/env bash
set -euo pipefail
cd /root/.openclaw/workspace/trading-pipeline
python3 ./agent-heartbeat.py >/dev/null
python3 - <<'PY'
import json, subprocess, pathlib
report = json.loads(pathlib.Path('./reports/agent-heartbeat.json').read_text())
payload = {
  'report': True,
  'type': report['reportType'],
  'summary': report['summary'],
  'active': report['active'],
  'rateLimited': report['rateLimited'],
  'down': report['down'],
  'agents': report['agents']
}
subprocess.run(['/root/.openclaw/workspace/trading-pipeline/emit-event.sh', 'critical_error', json.dumps(payload)], check=True)
PY
python3 ./notification-bridge.py >/dev/null
./run-ntfy-bridge.sh >/dev/null
