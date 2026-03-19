#!/usr/bin/env bash
set -euo pipefail
OUT_DIR="/root/.openclaw/workspace/trading-pipeline/runs/$(date +%Y%m%d-%H%M%S)-semi-auto"
mkdir -p "$OUT_DIR"
python3 - <<'PY' > "$OUT_DIR/market-snapshot.json"
import urllib.request, ssl, json
u='https://api-demo.bybit.com/v5/market/tickers?category=linear&symbol=BTCUSDT'
req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})
with urllib.request.urlopen(req,timeout=20,context=ssl.create_default_context()) as r:
    print(r.read().decode())
PY
python3 - <<'PY' "$OUT_DIR/market-snapshot.json" > "$OUT_DIR/derived-trigger.txt"
import json,sys
j=json.load(open(sys.argv[1]))
x=j['result']['list'][0]
price=float(x['lastPrice']); funding=float(x['fundingRate']); oi=float(x['openInterest'])
side='long' if funding >= -0.0002 else 'short'
entry=round(price+50,2) if side=='long' else round(price-50,2)
invalid=round(price-200,2) if side=='long' else round(price+200,2)
tp=round(price+600,2) if side=='long' else round(price-600,2)
print(f"Evalua este setup {side} ya definido para BTC:\n- contexto: bybit demo market snapshot\n- entry: {entry}\n- invalidación: {invalid}\n- take profit: {tp}\n- funding: {funding}\n- OI: {oi}\nQuiero flujo completo.")
PY
./run-full-bybit-demo.sh "$OUT_DIR/derived-trigger.txt" | tee "$OUT_DIR/final.txt"
echo "$OUT_DIR"
