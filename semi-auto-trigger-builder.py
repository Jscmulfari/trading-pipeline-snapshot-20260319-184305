#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
input_file = base / 'market-snapshot.json'
symbols_file = base / 'supported-symbols.json'
score_file = base / 'management' / 'setup-scores.json'
out_file = base / 'generated-trigger.txt'

snapshot = json.loads(input_file.read_text())
symbols = json.loads(symbols_file.read_text()) if symbols_file.exists() else {"symbols": ["BTCUSDT"]}
allowed = set(symbols.get('symbols', ['BTCUSDT']))
symbol = snapshot.get('symbol', 'BTCUSDT')
if symbol not in allowed:
    raise SystemExit(f'symbol not supported: {symbol}')
price = float(snapshot.get('price', 0))
bias = snapshot.get('bias', 'long')
confirmation = snapshot.get('confirmation', 'reclaim confirmado')
volatility = snapshot.get('volatility', 'media')
score = None
if score_file.exists():
    ranked = json.loads(score_file.read_text()).get('rankedSetups', [])
    for item in ranked:
        if item.get('symbol') == symbol:
            score = item
            break

if bias == 'short':
    entry = round(price * 0.999, 4)
    invalidation = round(price * 1.002, 4)
    take_profit = round(price * 0.993, 4)
    side_text = 'setup short'
else:
    entry = round(price * 1.001, 4)
    invalidation = round(price * 0.998, 4)
    take_profit = round(price * 1.007, 4)
    side_text = 'setup long'

score_line = ''
if score:
    score_line = f"- setup score: {score['score']} ({score['tier']})\\n- reward/risk estimado: {score['rewardRisk']}\\n"

text = f"""Evalúa este {side_text} ya definido para {symbol}:
- contexto: {confirmation}
{score_line}- entry: {entry}
- invalidación: {invalidation}
- take profit: {take_profit}
- volatilidad: {volatility}
Quiero flujo completo.
Generado: {datetime.now(UTC).isoformat()}
"""

out_file.write_text(text)
print(out_file)
