#!/usr/bin/env python3
import json
import os
import urllib.request
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
outbox = base / 'notifications' / 'outbox.jsonl'
bridge_dir = base / 'notifications' / 'discord-bridge'
bridge_dir.mkdir(parents=True, exist_ok=True)
state_file = bridge_dir / 'state.json'
status_file = bridge_dir / 'status.json'
attempts_file = bridge_dir / 'send-attempts.jsonl'
latest_file = bridge_dir / 'latest-send.json'

webhook_url = os.environ.get('DISCORD_WEBHOOK_URL', '').strip()
discord_user_id = os.environ.get('DISCORD_USER_ID', '').strip()

state = {'lastOffset': 0}
if state_file.exists():
    try:
        state = json.loads(state_file.read_text())
    except Exception:
        state = {'lastOffset': 0}

lines = []
if outbox.exists():
    lines = outbox.read_text().splitlines()

new_lines = lines[state.get('lastOffset', 0):]
processed = 0
sent = 0
blocked = 0

for line in new_lines:
    if not line.strip():
        continue
    event = json.loads(line)
    text = f"Trading event: {event.get('eventType')}\nPayload: {json.dumps(event.get('payload', {}), ensure_ascii=False)}"
    if discord_user_id:
        text = f"<@{discord_user_id}>\n" + text

    attempt = {
        'ts': datetime.now(UTC).isoformat(),
        'eventType': event.get('eventType'),
        'payload': event.get('payload', {}),
        'webhookConfigured': bool(webhook_url),
        'discordUserIdConfigured': bool(discord_user_id),
        'sent': False,
        'status': 'blocked'
    }

    if webhook_url:
        body = json.dumps({'content': text}).encode('utf-8')
        req = urllib.request.Request(webhook_url, data=body, headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                attempt['sent'] = 200 <= getattr(resp, 'status', 200) < 300
                attempt['status'] = 'sent' if attempt['sent'] else 'http_error'
                attempt['httpStatus'] = getattr(resp, 'status', 200)
        except Exception as e:
            attempt['status'] = 'error'
            attempt['error'] = str(e)
    else:
        attempt['status'] = 'blocked_missing_DISCORD_WEBHOOK_URL'
        blocked += 1

    if attempt.get('sent'):
        sent += 1

    with attempts_file.open('a') as f:
        f.write(json.dumps(attempt, ensure_ascii=False) + '\n')
    latest_file.write_text(json.dumps(attempt, indent=2, ensure_ascii=False))
    processed += 1

state['lastOffset'] = len(lines)
state_file.write_text(json.dumps(state, indent=2))
status_file.write_text(json.dumps({
    'updatedAt': datetime.now(UTC).isoformat(),
    'processed': processed,
    'sent': sent,
    'blocked': blocked,
    'webhookConfigured': bool(webhook_url),
    'discordUserIdConfigured': bool(discord_user_id),
    'requiredEnv': ['DISCORD_WEBHOOK_URL'],
    'optionalEnv': ['DISCORD_USER_ID']
}, indent=2))
print(status_file)
