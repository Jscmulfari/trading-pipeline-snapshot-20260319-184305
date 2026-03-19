#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
open_file = base / 'open-trades.json'
snapshot_file = base / 'market-snapshot.json'
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'management-report.json'

open_trades = json.loads(open_file.read_text()) if open_file.exists() else []
snapshot = json.loads(snapshot_file.read_text()) if snapshot_file.exists() else {}
price = float(snapshot.get('price', 0))

report = {
    'ts': datetime.now(UTC).isoformat(),
    'price': price,
    'managed': []
}

for trade in open_trades:
    status = trade.get('status', 'OPEN')
    action = 'HOLD'
    if status != 'OPEN':
        action = 'SKIP'
    else:
        side = trade.get('side', 'Buy')
        tp = float(trade.get('takeProfit', 0))
        sl = float(trade.get('stopLoss', 0))
        if side == 'Buy' and price >= tp:
            action = 'CLOSE_TP'
        elif side == 'Buy' and price <= sl:
            action = 'CLOSE_SL'
        elif side == 'Sell' and price <= tp:
            action = 'CLOSE_TP'
        elif side == 'Sell' and price >= sl:
            action = 'CLOSE_SL'
    report['managed'].append({
        'tradeId': trade.get('tradeId'),
        'symbol': trade.get('symbol'),
        'status': status,
        'action': action
    })

out_file.write_text(json.dumps(report, indent=2))
print(out_file)
