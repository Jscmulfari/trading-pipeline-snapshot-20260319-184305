#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
open_file = base / 'open-trades.json'
closed_file = base / 'closed-trades.jsonl'
learning_file = base / 'learning-log.jsonl'
management_file = base / 'management' / 'management-report.json'
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'close-report.json'

open_trades = json.loads(open_file.read_text()) if open_file.exists() else []
management = json.loads(management_file.read_text()) if management_file.exists() else {'managed': []}
actions = {item['tradeId']: item['action'] for item in management.get('managed', [])}
remaining = []
closed = []

for trade in open_trades:
    action = actions.get(trade.get('tradeId'), 'HOLD')
    if action.startswith('CLOSE_'):
        result = {
            'tradeId': trade.get('tradeId'),
            'symbol': trade.get('symbol'),
            'side': trade.get('side'),
            'closeReason': action,
            'closedAt': datetime.now(UTC).isoformat(),
            'entry': trade.get('entry'),
            'takeProfit': trade.get('takeProfit'),
            'stopLoss': trade.get('stopLoss'),
            'qty': trade.get('qty')
        }
        closed.append(result)
    else:
        remaining.append(trade)

open_file.write_text(json.dumps(remaining, indent=2))
with closed_file.open('a') as f:
    for item in closed:
        f.write(json.dumps(item) + '\n')
with learning_file.open('a') as f:
    for item in closed:
        learning = {
            'tradeId': item['tradeId'],
            'lesson': 'mantener setup con confirmación fuerte y respetar salida mecánica',
            'closeReason': item['closeReason'],
            'loggedAt': datetime.now(UTC).isoformat()
        }
        f.write(json.dumps(learning) + '\n')

out = {
    'ts': datetime.now(UTC).isoformat(),
    'closedCount': len(closed),
    'remainingOpen': len(remaining),
    'closed': closed
}
out_file.write_text(json.dumps(out, indent=2))
print(out_file)
