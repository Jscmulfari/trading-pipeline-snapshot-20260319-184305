#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
open_file = base / 'open-trades.json'
monitor_file = base / 'management' / 'bybit-monitor-report.json'
out_file = base / 'management' / 'polling-plan.json'

open_trades = json.loads(open_file.read_text()) if open_file.exists() else []
monitor = json.loads(monitor_file.read_text()) if monitor_file.exists() else {'managed': [], 'totals': {}}

mode = 'slow'
interval_seconds = 900
reason = 'no_open_positions'

if open_trades:
    mode = 'fast'
    interval_seconds = 60
    reason = 'open_position_detected'

if monitor.get('totals', {}).get('nearTakeProfitCount', 0) or monitor.get('totals', {}).get('nearStopLossCount', 0):
    mode = 'urgent'
    interval_seconds = 15
    reason = 'near_exit_detected'

out = {
    'ts': datetime.now(UTC).isoformat(),
    'mode': mode,
    'intervalSeconds': interval_seconds,
    'reason': reason,
    'openTrades': len(open_trades),
    'nearTakeProfitCount': monitor.get('totals', {}).get('nearTakeProfitCount', 0),
    'nearStopLossCount': monitor.get('totals', {}).get('nearStopLossCount', 0)
}
out_file.write_text(json.dumps(out, indent=2))
print(out_file)
