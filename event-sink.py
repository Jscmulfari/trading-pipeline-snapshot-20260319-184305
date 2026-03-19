#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
events_dir = base / 'events'
events_dir.mkdir(parents=True, exist_ok=True)
ledger = events_dir / 'events.jsonl'
latest = events_dir / 'latest-event.json'
summary = events_dir / 'event-summary.json'

allowed = {'trade_opened', 'trade_closed', 'trade_blocked', 'rate_limit', 'critical_error'}

if len(sys.argv) < 2:
    raise SystemExit('usage: event-sink.py <event_type> [json_payload]')

event_type = sys.argv[1]
if event_type not in allowed:
    raise SystemExit(f'unsupported event_type: {event_type}')

payload = {}
raw_payload = ' '.join(sys.argv[2:]).strip()
if raw_payload:
    payload = json.loads(raw_payload)

event = {
    'ts': datetime.now(UTC).isoformat(),
    'eventType': event_type,
    'payload': payload
}

with ledger.open('a') as f:
    f.write(json.dumps(event) + '\n')
latest.write_text(json.dumps(event, indent=2))

counts = {k: 0 for k in sorted(allowed)}
for line in ledger.read_text().splitlines():
    if not line.strip():
        continue
    item = json.loads(line)
    et = item.get('eventType')
    if et in counts:
        counts[et] += 1
summary.write_text(json.dumps({'updatedAt': datetime.now(UTC).isoformat(), 'counts': counts}, indent=2))
print(ledger)
