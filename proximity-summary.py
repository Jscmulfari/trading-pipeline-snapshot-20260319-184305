#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
proximity_file = base / 'management' / 'proximity-events.jsonl'
out_file = base / 'management' / 'proximity-summary.json'

items = []
if proximity_file.exists():
    for line in proximity_file.read_text().splitlines():
        line = line.strip()
        if line:
            items.append(json.loads(line))

near_tp = sum(1 for x in items if x.get('nearTakeProfit'))
near_sl = sum(1 for x in items if x.get('nearStopLoss'))
latest = items[-1] if items else None

summary = {
    'ts': datetime.now(UTC).isoformat(),
    'events': len(items),
    'nearTakeProfitCount': near_tp,
    'nearStopLossCount': near_sl,
    'latestTradeId': latest.get('tradeId') if latest else None,
    'latestSymbol': latest.get('symbol') if latest else None,
    'latestNearTakeProfit': latest.get('nearTakeProfit') if latest else None,
    'latestNearStopLoss': latest.get('nearStopLoss') if latest else None
}
out_file.write_text(json.dumps(summary, indent=2))
print(out_file)
