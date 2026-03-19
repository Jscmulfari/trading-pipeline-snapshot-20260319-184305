#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
open_file = base / 'open-trades.json'
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'open-trades-enrichment.json'

trades = json.loads(open_file.read_text()) if open_file.exists() else []
enriched = []
changed = 0

for trade in trades:
    entry = float(trade.get('entry') or 0)
    side = trade.get('side') or 'Buy'
    tp = float(trade.get('takeProfit') or 0)
    sl = float(trade.get('stopLoss') or 0)
    update = dict(trade)
    if entry > 0 and tp <= 0:
        update['takeProfit'] = round(entry * (1.006 if side == 'Buy' else 0.994), 8)
        changed += 1
    if entry > 0 and sl <= 0:
        update['stopLoss'] = round(entry * (0.997 if side == 'Buy' else 1.003), 8)
        changed += 1
    update['enrichedAt'] = datetime.now(UTC).isoformat()
    enriched.append(update)

open_file.write_text(json.dumps(enriched, indent=2))
out_file.write_text(json.dumps({
    'ts': datetime.now(UTC).isoformat(),
    'changedFields': changed,
    'trades': enriched
}, indent=2))
print(out_file)
