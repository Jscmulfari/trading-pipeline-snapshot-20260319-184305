#!/usr/bin/env python3
import json
import os
import re
from pathlib import Path

base = Path('/root/.openclaw/workspace/trading-pipeline')
runs = base / 'runs'
ledger_latest = base / 'ledger' / 'latest-bybit-demo-order.json'
out_dir = base / 'metrics'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'summary.json'

blocked = 0
executed = 0
run_entries = []
order_id = None
latest_ts = None

for run_dir in sorted([p for p in runs.iterdir() if p.is_dir()]):
    activation = run_dir / 'activation-check.txt'
    exec_log = run_dir / '6-bybit-demo.txt'
    status = 'unknown'
    reason = None
    if activation.exists():
        text = activation.read_text()
        m1 = re.search(r'^status=(.+)$', text, re.M)
        m2 = re.search(r'^reason=(.+)$', text, re.M)
        if m1:
            status = m1.group(1).strip()
        if m2:
            reason = m2.group(1).strip()
    if status == 'BLOCKED':
        blocked += 1
    if exec_log.exists():
        executed += 1
    run_entries.append({
        'runDir': str(run_dir),
        'activationStatus': status,
        'reason': reason,
        'executed': exec_log.exists(),
        'timestamp': run_dir.name
    })

if ledger_latest.exists():
    data = json.loads(ledger_latest.read_text())
    latest_ts = data.get('ts')
    order_id = (((data.get('response') or {}).get('result') or {}).get('orderId'))

summary = {
    'blockedRuns': blocked,
    'executedRuns': executed,
    'latestOrderId': order_id,
    'latestOrderTs': latest_ts,
    'runs': run_entries[-20:]
}

out_file.write_text(json.dumps(summary, indent=2))
print(out_file)
