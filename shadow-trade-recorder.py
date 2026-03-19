#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
config = json.loads((base / 'shadow-mode-config.json').read_text())
setup_scores = json.loads((base / 'management' / 'setup-scores.json').read_text()) if (base / 'management' / 'setup-scores.json').exists() else {'rankedSetups': []}
snapshots = json.loads((base / 'symbol-snapshots.json').read_text()) if (base / 'symbol-snapshots.json').exists() else {}
supported = json.loads((base / 'supported-symbols.json').read_text()) if (base / 'supported-symbols.json').exists() else {'defaults': {}}
risk_tiers = json.loads((base / 'risk-tiers.json').read_text()) if (base / 'risk-tiers.json').exists() else {'defaultTier': 'balanced', 'tiers': []}
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'shadow-trades.jsonl'
latest_file = out_dir / 'latest-shadow-trade.json'

tier_map = {t['name']: t for t in risk_tiers.get('tiers', [])}
default_tier = risk_tiers.get('defaultTier', 'balanced')
tier = tier_map.get(default_tier, {})

best = (setup_scores.get('rankedSetups') or [{}])[0]
symbol = best.get('symbol')
snapshot = snapshots.get(symbol, {})
defaults = (supported.get('defaults') or {}).get(symbol, {})
price = float(snapshot.get('price') or 0)
side = 'Buy' if best.get('bias') == 'long' else 'Sell'
trigger_type = best.get('triggerType')
score = best.get('score')
volatility = snapshot.get('volatility')
regime = snapshot.get('regime')
liquidation_zone = snapshot.get('liquidationZone')
volume_context = snapshot.get('volumeContext')
oi_funding = snapshot.get('oiFundingContext')
sweep_trap = snapshot.get('sweepTrapContext')
base_qty = float(defaults.get('qty') or 0)
qty = round(base_qty * float(tier.get('maxRiskPerTradePct', 1.0)), 6) if base_qty else None
entry = round(price * (1.001 if side == 'Buy' else 0.999), 8) if price else None
stop_loss = round(price * (0.998 if side == 'Buy' else 1.002), 8) if price else None
take_profit = round(price * (1.007 if side == 'Buy' else 0.993), 8) if price else None
risk_per_unit = round(abs(entry - stop_loss), 8) if entry and stop_loss else None
reward_per_unit = round(abs(take_profit - entry), 8) if entry and take_profit else None
reward_risk = round(reward_per_unit / risk_per_unit, 8) if risk_per_unit not in (None, 0) else None
accepted = reward_risk is not None and reward_risk >= float(tier.get('minRewardRisk', 1.5))
record = {
  'ts': datetime.now(UTC).isoformat(),
  'mode': config.get('mode'),
  'symbol': symbol,
  'side': side,
  'entry': entry,
  'takeProfit': take_profit,
  'stopLoss': stop_loss,
  'qty': qty,
  'triggerType': trigger_type,
  'score': score,
  'tier': best.get('tier'),
  'riskTier': default_tier,
  'riskTierAccepted': accepted,
  'riskTierMinRewardRisk': tier.get('minRewardRisk'),
  'riskTierMaxRiskPerTradePct': tier.get('maxRiskPerTradePct'),
  'rewardRisk': reward_risk,
  'volatility': volatility,
  'regime': regime,
  'liquidationZone': liquidation_zone,
  'volumeContext': volume_context,
  'oiFundingContext': oi_funding,
  'sweepTrapContext': sweep_trap,
  'confirmation': best.get('confirmation'),
  'requiredSignals': best.get('requiredSignals'),
  'requiredSignalsMatched': best.get('requiredSignalsMatched'),
  'allowedTriggerTypes': best.get('allowedTriggerTypes'),
  'closeEvaluation': {
    'status': 'pending',
    'realizedPnl': None,
    'closeReason': None
  }
}
with out_file.open('a') as f:
  f.write(json.dumps(record) + '\n')
latest_file.write_text(json.dumps(record, indent=2))
print(latest_file)
