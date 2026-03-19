#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
tracking = json.loads((base / 'management' / 'trade-tracking.json').read_text()) if (base / 'management' / 'trade-tracking.json').exists() else {}
report = json.loads((base / 'reports' / 'balance-pnl-report.json').read_text()) if (base / 'reports' / 'balance-pnl-report.json').exists() else {}
out_file = base / 'management' / 'report-consistency-audit.json'

tracking_realized = float(tracking.get('realizedPnlTotal', 0))
report_realized = float(report.get('realizedPnlTotal', 0))
consistent = abs(tracking_realized - report_realized) < 1e-9

out = {
  'ts': datetime.now(UTC).isoformat(),
  'trackingRealizedPnlTotal': tracking_realized,
  'reportRealizedPnlTotal': report_realized,
  'consistent': consistent,
  'successfulCloseCount': tracking.get('successfulCloseCount', 0),
  'failedCloseCount': tracking.get('failedCloseCount', 0),
  'pendingCloseCount': tracking.get('pendingCloseCount', 0)
}
out_file.write_text(json.dumps(out, indent=2))
print(out_file)
