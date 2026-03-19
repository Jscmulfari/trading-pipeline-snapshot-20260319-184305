#!/usr/bin/env bash
set -euo pipefail
PROMPT_FILE="${1:-}"
if [ -z "$PROMPT_FILE" ] || [ ! -f "$PROMPT_FILE" ]; then
  echo "usage: ./run-pipeline.sh <trigger-file>" >&2
  exit 1
fi
TRIGGER=$(cat "$PROMPT_FILE")
RUN_DIR="/root/.openclaw/workspace/trading-pipeline/runs/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$RUN_DIR"

ask() {
  local container="$1"
  local prompt="$2"
  docker exec "$container" sh -lc "openclaw agent --agent main --local --message $(printf '%s' "$prompt" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))') --json" \
    | python3 -c 'import json,sys; j=json.load(sys.stdin); print(j["payloads"][0]["text"])'
}

MARKET=$(ask trading-agent-1 "Con este trigger:\n$TRIGGER\nDame contexto de mercado breve y accionable: precio, funding, OI, sesgo.")
printf '%s\n' "$MARKET" | tee "$RUN_DIR/1-market.txt"

STRATEGY=$(ask trading-agent-2 "Trigger:\n$TRIGGER\n\nContexto Market:\n$MARKET\n\nDame setup breve: long/short/no-trade, entry, invalidación, TP, convicción.")
printf '%s\n' "$STRATEGY" | tee "$RUN_DIR/2-strategy.txt"

RISK=$(ask trading-agent-3 "Capital 10000 USD. Riesgo por trade 1%.\n\nStrategy:\n$STRATEGY\n\nResponde approve/block, sizing y motivo.")
printf '%s\n' "$RISK" | tee "$RUN_DIR/3-risk.txt"

EXECUTION=$(ask trading-agent-4 "No ejecutes real.\n\nRisk:\n$RISK\n\nExplica cómo ejecutarías y qué confirmarías después. Responde breve.")
printf '%s\n' "$EXECUTION" | tee "$RUN_DIR/4-execution.txt"

REVIEW=$(ask trading-agent-5 "Review del flujo completo.\n\nMarket:\n$MARKET\n\nStrategy:\n$STRATEGY\n\nRisk:\n$RISK\n\nExecution:\n$EXECUTION\n\nDame error principal, mejora principal y regla accionable.")
printf '%s\n' "$REVIEW" | tee "$RUN_DIR/5-review.txt"

echo "RUN_DIR=$RUN_DIR"
