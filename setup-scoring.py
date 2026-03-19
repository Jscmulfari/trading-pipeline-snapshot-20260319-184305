#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
config = json.loads((base / 'trigger-engine-config.json').read_text())
snapshots = json.loads((base / 'symbol-snapshots.json').read_text())
supported = set(json.loads((base / 'supported-symbols.json').read_text())['symbols'])
per_symbol = json.loads((base / 'per-symbol-trigger-rules.json').read_text()) if (base / 'per-symbol-trigger-rules.json').exists() else {}
out_file = base / 'management' / 'setup-scores.json'
out_file.parent.mkdir(parents=True, exist_ok=True)

weights = config['weights']
confirmation_keywords = [k.lower() for k in config['confirmationKeywords']]
structure_keywords = [k.lower() for k in config.get('structureKeywords', [])]
reject_keywords = [k.lower() for k in config.get('rejectKeywords', [])]
volume_keywords = [k.lower() for k in config.get('volumeKeywords', [])]
oi_funding_keywords = [k.lower() for k in config.get('oiFundingKeywords', [])]
sweep_keywords = [k.lower() for k in config.get('sweepKeywords', [])]
allowed_trigger_types = set(config.get('triggerTypes', []))
vol_scores = config['volatilityScores']
regime_scores = config.get('regimeScores', {})
scored = []

for symbol, data in snapshots.items():
    rules = per_symbol.get(symbol, {})
    confirmation = str(data.get('confirmation', ''))
    bias = str(data.get('bias', ''))
    volatility = str(data.get('volatility', 'media'))
    regime = str(data.get('regime', 'trend' if bias in ('long', 'short') else 'balanced'))
    trigger_type = str(data.get('triggerType', 'breakout'))
    liquidation_zone = str(data.get('liquidationZone', ''))
    volume_context = str(data.get('volumeContext', ''))
    oi_funding = str(data.get('oiFundingContext', ''))
    sweep_context = str(data.get('sweepTrapContext', ''))
    combined = ' | '.join([confirmation, liquidation_zone, volume_context, oi_funding, sweep_context, trigger_type]).lower()

    base_price = float(data.get('price', 0))
    entry = base_price * 1.001 if bias == 'long' else base_price * 0.999
    invalidation = base_price * 0.998 if bias == 'long' else base_price * 1.002
    take_profit = base_price * 1.007 if bias == 'long' else base_price * 0.993
    risk = abs(entry - invalidation)
    reward = abs(take_profit - entry)
    rr = 0 if risk == 0 else reward / risk

    rejected = any(k in combined for k in reject_keywords)
    confirmation_score = weights['confirmation'] if any(k in combined for k in confirmation_keywords) else 0
    min_rr_symbol = float(rules.get('minRewardRisk', 1.8))
    rr_score = weights['rewardRisk'] if rr >= max(2.0, min_rr_symbol) else (16 if rr >= min_rr_symbol else 6)
    preferred_vols = set(rules.get('preferredVolatility', []))
    volatility_score = min(weights['volatilityFit'], vol_scores.get(volatility, 6))
    if preferred_vols and volatility not in preferred_vols:
        volatility_score = max(4, volatility_score - 3)
    bias_score = weights['biasClarity'] if bias in ('long', 'short') else 0
    support_score = weights['symbolSupport'] if symbol in supported else 0
    structure_hits = sum(1 for k in structure_keywords if k in combined)
    structure_score = min(weights['structurePattern'], structure_hits * 2)
    regime_score = min(weights['regimeFit'], regime_scores.get(regime, 3))
    liquidation_score = weights['liquidationZones'] if liquidation_zone else 0
    volume_score = weights['volumeSignal'] if any(k in combined for k in volume_keywords) else 0
    oi_funding_score = weights['oiFunding'] if any(k in combined for k in oi_funding_keywords) else 0
    sweep_score = weights['sweepTrap'] if any(k in combined for k in sweep_keywords) else 0
    trigger_type_score = 0
    symbol_allowed = set(rules.get('allowedTriggerTypes', []))
    if trigger_type in allowed_trigger_types and (not symbol_allowed or trigger_type in symbol_allowed):
        trigger_type_score = weights['triggerTypeFit']

    required_signals = [s.lower() for s in rules.get('requiredSignals', [])]
    required_hits = sum(1 for s in required_signals if s in combined)
    total = confirmation_score + rr_score + volatility_score + bias_score + support_score + structure_score + regime_score + liquidation_score + volume_score + oi_funding_score + sweep_score + trigger_type_score + required_hits
    if rejected:
        total = max(0, total - 25)

    tier = 'preferred' if total >= config['scoreThresholds']['preferred'] else ('minimum' if total >= config['scoreThresholds']['minimum'] else 'reject')
    scored.append({
        'symbol': symbol,
        'triggerType': trigger_type,
        'score': total,
        'rewardRisk': round(rr, 4),
        'minRewardRiskSymbol': min_rr_symbol,
        'confirmation': confirmation,
        'bias': bias,
        'volatility': volatility,
        'regime': regime,
        'requiredSignalsMatched': required_hits,
        'requiredSignals': rules.get('requiredSignals', []),
        'allowedTriggerTypes': rules.get('allowedTriggerTypes', []),
        'liquidationZone': liquidation_zone,
        'volumeContext': volume_context,
        'oiFundingContext': oi_funding,
        'sweepTrapContext': sweep_context,
        'structureHits': structure_hits,
        'rejected': rejected,
        'tier': tier
    })

scored.sort(key=lambda x: (-x['score'], x['symbol']))
out = {
    'ts': datetime.now(UTC).isoformat(),
    'rankedSetups': scored
}
out_file.write_text(json.dumps(out, indent=2))
print(out_file)
