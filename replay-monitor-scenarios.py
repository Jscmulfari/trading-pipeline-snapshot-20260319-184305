#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'monitor-scenarios.json'
polling_file = out_dir / 'monitor-scenarios-polling.json'

trade = {
  'tradeId': 'scenario-trade-1',
  'symbol': 'BTCUSDT',
  'side': 'Buy',
  'entry': 71000.0,
  'takeProfit': 71300.0,
  'stopLoss': 70850.0,
  'qty': 0.001,
  'status': 'OPEN'
}

prices = {
  'hold': 71100.0,
  'near_take_profit': 71285.0,
  'near_stop_loss': 70867.0,
  'close_tp': 71310.0,
  'close_sl': 70840.0
}

def pct_distance(price, level):
  return round(abs((level - price) / price) * 100, 4)

scenarios = []
for name, price in prices.items():
  dtp = pct_distance(price, trade['takeProfit'])
  dsl = pct_distance(price, trade['stopLoss'])
  near_tp = dtp <= 0.25
  near_sl = dsl <= 0.25
  action = 'HOLD'
  if price >= trade['takeProfit']:
    action = 'CLOSE_TP'
  elif price <= trade['stopLoss']:
    action = 'CLOSE_SL'
  scenarios.append({
    'scenario': name,
    'tradeId': trade['tradeId'],
    'symbol': trade['symbol'],
    'price': price,
    'distanceToTakeProfitPct': dtp,
    'distanceToStopLossPct': dsl,
    'nearTakeProfit': near_tp,
    'nearStopLoss': near_sl,
    'action': action
  })

urgent = sum(1 for s in scenarios if s['nearTakeProfit'] or s['nearStopLoss'])
polling = {
  'ts': datetime.now(UTC).isoformat(),
  'scenarios': len(scenarios),
  'urgentScenarioCount': urgent,
  'recommendedMode': 'urgent' if urgent else 'fast',
  'recommendedIntervalSeconds': 15 if urgent else 60
}

out_file.write_text(json.dumps({'ts': datetime.now(UTC).isoformat(), 'trade': trade, 'scenarios': scenarios}, indent=2))
polling_file.write_text(json.dumps(polling, indent=2))
print(out_file)
