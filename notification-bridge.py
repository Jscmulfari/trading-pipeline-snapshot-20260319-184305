#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
events_file = base / 'events' / 'events.jsonl'
out_dir = base / 'notifications'
out_dir.mkdir(parents=True, exist_ok=True)
outbox_file = out_dir / 'outbox.jsonl'
state_file = out_dir / 'bridge-state.json'
latest_file = out_dir / 'latest-notification.json'
status_file = out_dir / 'bridge-status.json'

last_offset = 0
if state_file.exists():
    try:
        last_offset = int(json.loads(state_file.read_text()).get('lastOffset', 0))
    except Exception:
        last_offset = 0

lines = []
if events_file.exists():
    lines = events_file.read_text().splitlines()

new_events = lines[last_offset:]
written = 0
for line in new_events:
    if not line.strip():
        continue
    event = json.loads(line)
    notification = {
        'ts': datetime.now(UTC).isoformat(),
        'sourceEventTs': event.get('ts'),
        'eventType': event.get('eventType'),
        'payload': event.get('payload', {}),
        'deliveryMode': 'runtime-readable-outbox',
        'pushToDiscordChatAvailable': False,
        'reason': 'message_tool_not_available_in_current_runtime'
    }
    with outbox_file.open('a') as f:
        f.write(json.dumps(notification) + '\n')
    latest_file.write_text(json.dumps(notification, indent=2))
    written += 1

state_file.write_text(json.dumps({'lastOffset': len(lines)}, indent=2))
status_file.write_text(json.dumps({
    'updatedAt': datetime.now(UTC).isoformat(),
    'eventsSeen': len(lines),
    'notificationsWritten': written,
    'deliveryMode': 'runtime-readable-outbox',
    'pushToDiscordChatAvailable': False,
    'failurePoint': 'Discord push requires a native messaging tool not exposed in this runtime',
    'closestWorkingMechanism': 'events -> notification outbox files readable from current runtime'
}, indent=2))
print(status_file)
