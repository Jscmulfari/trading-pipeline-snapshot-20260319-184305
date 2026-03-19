#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
log_files = [
    base / 'management' / 'bybit-monitor.log',
    base / 'automation' / 'cron.log'
]
out_file = base / 'management' / 'rate-limit-alert.json'

hits = []
patterns = ['rate limit', 'too many requests', '429', 'retCode":10006', 'retCode: 10006']

for log_file in log_files:
    if not log_file.exists():
        continue
    text = log_file.read_text(errors='ignore')
    lower = text.lower()
    if any(p.lower() in lower for p in patterns):
        hits.append(str(log_file))

out = {
    'ts': datetime.now(UTC).isoformat(),
    'rateLimitDetected': bool(hits),
    'sources': hits,
    'notificationPath': str(out_file)
}
out_file.write_text(json.dumps(out, indent=2))

if hits:
    payload = json.dumps({'sources': hits, 'notificationPath': str(out_file)})
    subprocess.run(['/root/.openclaw/workspace/trading-pipeline/emit-event.sh', 'rate_limit', payload], check=False)

print(out_file)
