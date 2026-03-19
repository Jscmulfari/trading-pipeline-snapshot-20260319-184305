#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
trigger_path = Path(sys.argv[1]) if len(sys.argv) > 1 else base / 'sample-bybit-demo-trigger.json'
tiers_file = base / 'risk-tiers.json'
out_file = base / 'management' / 'risk-tier-application.json'
out_file.parent.mkdir(parents=True, exist_ok=True)

trigger = json.loads(trigger_path.read_text()) if trigger_path.exists() else {}
tiers = json.loads(tiers_file.read_text()) if tiers_file.exists() else {'tiers': [], 'defaultTier': 'balanced'}
default_tier = trigger.get('riskTier') or tiers.get('defaultTier', 'balanced')
tier_map = {t['name']: t for t in tiers.get('tiers', [])}
tier = tier_map.get(default_tier, {})

base_qty = float(trigger.get('qty') or 0.001)
min_rr = float(tier.get('minRewardRisk', 1.5))
max_risk_pct = float(tier.get('maxRiskPerTradePct', 1.0))
entry = float(trigger.get('entry') or 0)
tp = float(trigger.get('takeProfit') or 0)
sl = float(trigger.get('stopLoss') or 0)
risk = abs(entry - sl) if entry and sl else 0
reward = abs(tp - entry) if tp and entry else 0
rr = (reward / risk) if risk else 0

if risk and rr >= min_rr:
    decision = 'approve'
    qty_scale = max_risk_pct
elif risk and rr >= (min_rr * 0.85):
    decision = 'approve_reduced'
    qty_scale = max_risk_pct * 0.5
else:
    decision = 'block'
    qty_scale = max_risk_pct

scaled_qty = round(base_qty * qty_scale, 6)
accepted = decision in ('approve', 'approve_reduced')

audit = {
    'ts': datetime.now(UTC).isoformat(),
    'riskTier': default_tier,
    'inputQty': base_qty,
    'scaledQty': scaled_qty,
    'minRewardRiskRequired': min_rr,
    'rewardRiskObserved': round(rr, 8),
    'decision': decision,
    'accepted': accepted,
    'entry': entry,
    'takeProfit': tp,
    'stopLoss': sl
}

trigger['riskTier'] = default_tier
trigger['qty'] = str(scaled_qty)
trigger['tierAccepted'] = accepted
trigger['tierDecision'] = decision
trigger['tierMinRewardRisk'] = min_rr
trigger['rewardRiskObserved'] = round(rr, 8)
trigger_path.write_text(json.dumps(trigger, indent=2))
out_file.write_text(json.dumps(audit, indent=2))
print(out_file)
