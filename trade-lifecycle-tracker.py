#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
closed_file = base / 'closed-trades.jsonl'
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'trade-tracking.json'

entries = []
if closed_file.exists():
    for line in closed_file.read_text().splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))

tracked = []
realized_total = 0.0
pending_close = 0
failed_close = 0
successful_close = 0

for item in entries:
    entry = float(item.get('entry') or 0)
    qty = float(item.get('qty') or 0)
    side = item.get('side') or 'Buy'
    monitored_price = float(item.get('monitoredPrice') or entry)
    close_reason = item.get('closeReason') or 'UNKNOWN'
    opened_at = item.get('openedAt')
    closed_at = item.get('closedAt')
    response = item.get('closeResponse') or {}
    ret_code = response.get('retCode')
    close_confirmed = ret_code == 0

    if item.get('exitPrice') is not None:
        exit_price = float(item.get('exitPrice'))
    elif close_reason == 'CLOSE_TP':
        exit_price = float(item.get('takeProfit') or monitored_price)
    elif close_reason == 'CLOSE_SL':
        exit_price = float(item.get('stopLoss') or monitored_price)
    else:
        exit_price = monitored_price

    theoretical_pnl = (exit_price - entry) * qty if side == 'Buy' else (entry - exit_price) * qty
    realized_pnl = round(theoretical_pnl, 8) if close_confirmed else 0.0
    if close_confirmed:
        successful_close += 1
        realized_total += realized_pnl
    elif ret_code is None:
        pending_close += 1
    else:
        failed_close += 1

    win_loss = 'WIN' if realized_pnl > 0 else ('LOSS' if realized_pnl < 0 else 'FLAT')
    duration_seconds = None
    try:
        if opened_at and closed_at:
            duration_seconds = int((datetime.fromisoformat(closed_at.replace('Z', '+00:00')) - datetime.fromisoformat(opened_at.replace('Z', '+00:00'))).total_seconds())
    except Exception:
        duration_seconds = None

    tracked.append({
        'tradeId': item.get('tradeId'),
        'symbol': item.get('symbol'),
        'side': side,
        'entry': entry,
        'exit': exit_price,
        'qty': qty,
        'theoreticalPnl': round(theoretical_pnl, 8),
        'realizedPnl': realized_pnl,
        'durationSeconds': duration_seconds,
        'closeReason': close_reason,
        'closeRetCode': ret_code,
        'closeConfirmed': close_confirmed,
        'winLoss': win_loss,
        'openedAt': opened_at,
        'closedAt': closed_at,
        'lifecycle': {
            'opened': bool(opened_at),
            'closed': bool(closed_at),
            'source': item.get('source', 'management-close')
        }
    })

summary = {
    'ts': datetime.now(UTC).isoformat(),
    'trackedTrades': len(tracked),
    'successfulCloseCount': successful_close,
    'failedCloseCount': failed_close,
    'pendingCloseCount': pending_close,
    'realizedPnlTotal': round(realized_total, 8),
    'trades': tracked
}
out_file.write_text(json.dumps(summary, indent=2))
print(out_file)
