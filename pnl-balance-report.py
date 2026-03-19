#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC, timedelta

base = Path('/root/.openclaw/workspace/trading-pipeline')
tracking_file = base / 'management' / 'trade-tracking.json'
out_dir = base / 'reports'
out_dir.mkdir(parents=True, exist_ok=True)
report_file = out_dir / 'balance-pnl-report.json'

starting_balance = 100.0
tracking = json.loads(tracking_file.read_text()) if tracking_file.exists() else {}
trades = tracking.get('trades', [])
realized_total = float(tracking.get('realizedPnlTotal', 0))
current_balance = starting_balance + realized_total
now = datetime.now(UTC)
yesterday = (now - timedelta(days=1)).date()
prev_day_pnl = 0.0
wins = 0
losses = 0
successful_close_count = 0
failed_close_count = int(tracking.get('failedCloseCount', 0))
pending_close_count = int(tracking.get('pendingCloseCount', 0))

for t in trades:
    pnl = float(t.get('realizedPnl', 0))
    if t.get('closeConfirmed'):
        successful_close_count += 1
    if pnl > 0:
        wins += 1
    elif pnl < 0:
        losses += 1
    closed_at = t.get('closedAt')
    if not closed_at:
        continue
    try:
        dt = datetime.fromisoformat(closed_at.replace('Z', '+00:00'))
    except Exception:
        continue
    if dt.date() == yesterday:
        prev_day_pnl += pnl

report = {
    'ts': now.isoformat(),
    'reportType': 'balance_pnl_summary',
    'startingBalance': starting_balance,
    'currentBalance': round(current_balance, 8),
    'realizedPnlTotal': round(realized_total, 8),
    'previousDayPnl': round(prev_day_pnl, 8),
    'trackedTrades': len(trades),
    'successfulCloseCount': successful_close_count,
    'failedCloseCount': failed_close_count,
    'pendingCloseCount': pending_close_count,
    'wins': wins,
    'losses': losses,
    'winRate': round((wins / successful_close_count * 100), 2) if successful_close_count else 0.0
}
report_file.write_text(json.dumps(report, indent=2))
print(report_file)
