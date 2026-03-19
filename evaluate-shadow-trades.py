#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
shadow_file = base / 'management' / 'shadow-trades.jsonl'
out_file = base / 'management' / 'shadow-evaluation.json'

entries = []
if shadow_file.exists():
    for line in shadow_file.read_text().splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))

def safe_float(v):
    try:
        return float(v)
    except Exception:
        return None

def data_quality(item):
    required = ['symbol', 'triggerType', 'score', 'entry', 'takeProfit', 'stopLoss']
    present = sum(1 for k in required if item.get(k) not in (None, ''))
    ratio = present / len(required)
    if ratio >= 1:
        return 'complete', ratio
    if ratio >= 0.66:
        return 'partial', ratio
    return 'sparse', ratio

def classify(rr, score, trigger_type, volatility, quality, required_matched):
    if rr is None:
        return 'neutral', 'insufficient_data'
    if quality == 'sparse':
        return 'neutral', 'low_data_quality'
    if rr >= 2.0 and (score or 0) >= 80 and (required_matched or 0) >= 2:
        return 'good_block', 'high_quality_shadow_setup'
    if rr >= 1.5 and trigger_type in ('breakout', 'reclaim', 'continuation') and quality in ('complete', 'partial'):
        return 'good_block', 'acceptable_trend_setup'
    if rr < 1.2:
        return 'bad_block', 'weak_shadow_setup'
    if trigger_type in ('mean_reversion', 'sweep') and volatility in ('alta', 'media-alta') and rr < 1.5:
        return 'bad_block', 'unstable_counter_move_setup'
    return 'neutral', 'mixed_shadow_setup'

def temporal_projection(entry, tp, sl, side):
    if entry is None or tp is None or sl is None:
        return {
            'horizonBars': None,
            'projectedOutcome': 'unknown',
            'projectedExit': None,
            'projectedHit': None
        }
    reward = abs(tp - entry)
    risk = abs(entry - sl)
    if reward <= 0 or risk <= 0:
        return {
            'horizonBars': None,
            'projectedOutcome': 'unknown',
            'projectedExit': None,
            'projectedHit': None
        }
    if reward <= risk:
        projected_hit = 'stop_loss_first'
        projected_exit = sl
        projected_outcome = 'bad_block'
        horizon = 4
    elif reward <= risk * 1.5:
        projected_hit = 'mixed_path'
        projected_exit = entry
        projected_outcome = 'neutral'
        horizon = 8
    else:
        projected_hit = 'take_profit_first'
        projected_exit = tp
        projected_outcome = 'good_block'
        horizon = 12
    return {
        'horizonBars': horizon,
        'projectedOutcome': projected_outcome,
        'projectedExit': round(projected_exit, 8),
        'projectedHit': projected_hit
    }

evaluated = []
for idx, item in enumerate(entries, start=1):
    entry = safe_float(item.get('entry'))
    tp = safe_float(item.get('takeProfit'))
    sl = safe_float(item.get('stopLoss'))
    trigger_type = item.get('triggerType')
    score = safe_float(item.get('score'))
    volatility = item.get('volatility')
    required_matched = item.get('requiredSignalsMatched')
    side = item.get('side') or ('Buy' if (tp is not None and entry is not None and tp > entry) else 'Sell')
    quality, quality_ratio = data_quality(item)

    if entry is None or tp is None or sl is None:
        mfe = None
        mae = None
        rr = None
        tp_distance_pct = None
        sl_distance_pct = None
        expected_direction = 'unknown'
        temporal = temporal_projection(entry, tp, sl, side)
        classification, outcome = classify(rr, score, trigger_type, volatility, quality, required_matched)
    else:
        mfe = round(abs(tp - entry), 8)
        mae = round(abs(entry - sl), 8)
        rr = round(mfe / mae, 8) if mae not in (0, None) else None
        tp_distance_pct = round(abs(tp - entry) / entry * 100, 4) if entry else None
        sl_distance_pct = round(abs(entry - sl) / entry * 100, 4) if entry else None
        expected_direction = 'long' if tp > entry else 'short'
        temporal = temporal_projection(entry, tp, sl, side)
        classification, outcome = classify(rr, score, trigger_type, volatility, quality, required_matched)

    evaluated.append({
        'shadowId': idx,
        'tradeId': item.get('tradeId'),
        'symbol': item.get('symbol'),
        'triggerType': trigger_type,
        'score': score,
        'tier': item.get('tier'),
        'riskTier': item.get('riskTier'),
        'volatility': volatility,
        'regime': item.get('regime'),
        'entry': item.get('entry'),
        'takeProfit': item.get('takeProfit'),
        'stopLoss': item.get('stopLoss'),
        'mfe': mfe,
        'mae': mae,
        'rewardRisk': rr,
        'tpDistancePct': tp_distance_pct,
        'slDistancePct': sl_distance_pct,
        'expectedDirection': expected_direction,
        'requiredSignalsMatched': required_matched,
        'dataQuality': quality,
        'dataQualityRatio': round(quality_ratio, 4),
        'temporal': temporal,
        'classification': classification,
        'outcome': outcome
    })

by_trigger = {}
by_symbol = {}
by_quality = {}
by_temporal = {}
for row in evaluated:
    trig = row['triggerType'] or 'unknown'
    sym = row['symbol'] or 'unknown'
    qual = row['dataQuality'] or 'unknown'
    temp = row['temporal']['projectedOutcome'] or 'unknown'
    for bucket, key in ((by_trigger, trig), (by_symbol, sym), (by_quality, qual), (by_temporal, temp)):
        bucket.setdefault(key, {'count': 0, 'good': 0, 'bad': 0, 'neutral': 0})
        bucket[key]['count'] += 1
        if row['classification'] == 'good_block':
            bucket[key]['good'] += 1
        elif row['classification'] == 'bad_block':
            bucket[key]['bad'] += 1
        else:
            bucket[key]['neutral'] += 1

summary = {
    'ts': datetime.now(UTC).isoformat(),
    'evaluatedTrades': len(evaluated),
    'goodBlockCount': sum(1 for x in evaluated if x['classification'] == 'good_block'),
    'badBlockCount': sum(1 for x in evaluated if x['classification'] == 'bad_block'),
    'neutralCount': sum(1 for x in evaluated if x['classification'] == 'neutral'),
    'qualityCounts': {
        'complete': sum(1 for x in evaluated if x['dataQuality'] == 'complete'),
        'partial': sum(1 for x in evaluated if x['dataQuality'] == 'partial'),
        'sparse': sum(1 for x in evaluated if x['dataQuality'] == 'sparse')
    },
    'segmentation': {
      'byTriggerType': by_trigger,
      'bySymbol': by_symbol,
      'byDataQuality': by_quality,
      'byTemporalOutcome': by_temporal
    },
    'trades': evaluated
}
out_file.write_text(json.dumps(summary, indent=2))
print(out_file)
