#!/usr/bin/env python3
import json
from pathlib import Path

base = Path('/root/.openclaw/workspace/trading-pipeline')
state_file = base / 'rotation-state.json'
snapshots_file = base / 'symbol-snapshots.json'
market_file = base / 'market-snapshot.json'
out_file = base / 'rotation-last-run.json'

state = json.loads(state_file.read_text())
snapshots = json.loads(snapshots_file.read_text())
symbols = state['symbols']
next_index = (state.get('currentIndex', 0) + 1) % len(symbols)
symbol = symbols[next_index]
data = snapshots[symbol]

market_payload = {
    'symbol': symbol,
    'supportedSymbols': symbols,
    'price': data['price'],
    'bias': data['bias'],
    'confirmation': data['confirmation'],
    'volatility': data['volatility']
}
market_file.write_text(json.dumps(market_payload, indent=2))

state['currentIndex'] = next_index
state['lastSymbol'] = symbol
state_file.write_text(json.dumps(state, indent=2))

out = {
    'rotatedTo': symbol,
    'currentIndex': next_index,
    'marketSnapshotFile': str(market_file)
}
out_file.write_text(json.dumps(out, indent=2))
print(out_file)
