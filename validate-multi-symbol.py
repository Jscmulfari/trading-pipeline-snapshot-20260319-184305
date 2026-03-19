#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

base = Path('/root/.openclaw/workspace/trading-pipeline')
snapshots = json.loads((base / 'symbol-snapshots.json').read_text())
results_dir = base / 'runs' / 'multi-symbol-validate'
results_dir.mkdir(parents=True, exist_ok=True)
market_snapshot_file = base / 'market-snapshot.json'

for symbol, data in snapshots.items():
    payload = {
        'symbol': symbol,
        'supportedSymbols': ['BTCUSDT', 'ETHUSDT', 'SOLUSDT'],
        'price': data['price'],
        'bias': data['bias'],
        'confirmation': data['confirmation'],
        'volatility': data['volatility']
    }
    market_snapshot_file.write_text(json.dumps(payload, indent=2))
    subprocess.run([str(base / 'semi-auto-trigger-builder.py')], check=True)
    generated = (base / 'generated-trigger.txt').read_text()
    (results_dir / f'{symbol}-trigger.txt').write_text(generated)
    subprocess.run([str(base / 'activation-gate.sh'), str(results_dir / f'{symbol}-trigger.txt'), str(results_dir / symbol)], check=False)

summary = {
    'symbols': list(snapshots.keys()),
    'resultsDir': str(results_dir)
}
(results_dir / 'summary.json').write_text(json.dumps(summary, indent=2))
print(results_dir)
