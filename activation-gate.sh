#!/usr/bin/env bash
set -euo pipefail
TRIGGER_FILE="${1:-}"
RUN_DIR="${2:-}"
RISK_FILE="${3:-}"
RULES_FILE="/root/.openclaw/workspace/trading-pipeline/activation-rules.env"

if [ -z "$TRIGGER_FILE" ] || [ ! -f "$TRIGGER_FILE" ]; then
  echo "usage: ./activation-gate.sh <trigger-file> <run-dir> [risk-file]" >&2
  exit 1
fi
if [ -z "$RUN_DIR" ]; then
  echo "run-dir required" >&2
  exit 1
fi
mkdir -p "$RUN_DIR"

ACTIVATION_MIN_RR=$(grep '^ACTIVATION_MIN_RR=' "$RULES_FILE" 2>/dev/null | head -1 | cut -d= -f2-)
ACTIVATION_REQUIRE_CONFIRMATION_KEYWORD=$(grep '^ACTIVATION_REQUIRE_CONFIRMATION_KEYWORD=' "$RULES_FILE" 2>/dev/null | head -1 | cut -d= -f2-)
ACTIVATION_REQUIRE_EXPLICIT_SIDE=$(grep '^ACTIVATION_REQUIRE_EXPLICIT_SIDE=' "$RULES_FILE" 2>/dev/null | head -1 | cut -d= -f2-)
ACTIVATION_CONFIRMATION_REGEX=$(grep '^ACTIVATION_CONFIRMATION_REGEX=' "$RULES_FILE" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "'")
ACTIVATION_REJECT_REGEX=$(grep '^ACTIVATION_REJECT_REGEX=' "$RULES_FILE" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "'")
: "${ACTIVATION_MIN_RR:=2.0}"
: "${ACTIVATION_REQUIRE_CONFIRMATION_KEYWORD:=1}"
: "${ACTIVATION_REQUIRE_EXPLICIT_SIDE:=1}"
: "${ACTIVATION_CONFIRMATION_REGEX:=reclaim confirmado|aceptación en 5m|acceptance in 5m|aceptación|acceptance|confirmado}"
: "${ACTIVATION_REJECT_REGEX:=sin confirmación|duda|chop|rango sucio|posible|quizá|quizas|tal vez|podría|podria|esperar confirmación}"

TEXT=$(cat "$TRIGGER_FILE")
ENTRY=$(printf '%s\n' "$TEXT" | sed -n 's/.*entry:[[:space:]]*\([0-9][0-9.]*\).*/\1/p' | head -1)
INVALIDATION=$(printf '%s\n' "$TEXT" | sed -n 's/.*invalidación:[[:space:]]*\([0-9][0-9.]*\).*/\1/p' | head -1)
TP=$(printf '%s\n' "$TEXT" | sed -n 's/.*take profit:[[:space:]]*\([0-9][0-9.]*\).*/\1/p' | head -1)
SIDE="unknown"
printf '%s\n' "$TEXT" | grep -Eiq 'setup long|long' && SIDE="long"
printf '%s\n' "$TEXT" | grep -Eiq 'setup short|short' && SIDE="short"

STATUS="BLOCKED"
REASON="missing_levels"
RR="0"
CONFIRMATION="false"
AMBIGUOUS="false"
RISK_OK="true"

if printf '%s\n' "$TEXT" | grep -Eiq "$ACTIVATION_REJECT_REGEX"; then
  AMBIGUOUS="true"
  REASON="ambiguous_confirmation"
fi

if [ -n "$ENTRY" ] && [ -n "$INVALIDATION" ] && [ -n "$TP" ]; then
  RR=$(python3 - <<PY
entry=float("$ENTRY")
invalid=float("$INVALIDATION")
tp=float("$TP")
side="$SIDE"
if side == "short":
    risk=max(invalid-entry, 0.0)
    reward=max(entry-tp, 0.0)
else:
    risk=max(entry-invalid, 0.0)
    reward=max(tp-entry, 0.0)
print(0 if risk <= 0 else round(reward/risk, 4))
PY
)
  [ "$AMBIGUOUS" = "false" ] && REASON="rr_below_threshold"
fi

if printf '%s\n' "$TEXT" | grep -Eiq "$ACTIVATION_CONFIRMATION_REGEX"; then
  CONFIRMATION="true"
fi

if [ -n "$RISK_FILE" ] && [ -f "$RISK_FILE" ] && grep -Eiq 'BLOCK|block|reject|denied' "$RISK_FILE"; then
  RISK_OK="false"
  REASON="risk_blocked"
fi

python3 - <<PY > /tmp/activation_cmp.txt
rr=float("$RR")
min_rr=float("$ACTIVATION_MIN_RR")
print("ok" if rr >= min_rr else "no")
PY
RR_OK=$(cat /tmp/activation_cmp.txt)
rm -f /tmp/activation_cmp.txt

if [ "$SIDE" = "unknown" ] && [ "$ACTIVATION_REQUIRE_EXPLICIT_SIDE" = "1" ]; then
  REASON="missing_explicit_side"
elif [ "$AMBIGUOUS" = "true" ] && [ "$REASON" != "risk_blocked" ]; then
  REASON="ambiguous_confirmation"
elif [ "$RR_OK" = "ok" ] && { [ "$ACTIVATION_REQUIRE_CONFIRMATION_KEYWORD" != "1" ] || [ "$CONFIRMATION" = "true" ]; } && [ "$RISK_OK" = "true" ]; then
  STATUS="ACTIVE"
  REASON="trigger_active"
elif [ "$RR_OK" != "ok" ] && [ "$REASON" != "risk_blocked" ]; then
  REASON="rr_below_threshold"
elif [ "$CONFIRMATION" != "true" ] && [ "$ACTIVATION_REQUIRE_CONFIRMATION_KEYWORD" = "1" ] && [ "$REASON" != "risk_blocked" ]; then
  REASON="missing_confirmation"
fi

cat > "$RUN_DIR/activation-check.txt" <<EOF
status=$STATUS
reason=$REASON
side=$SIDE
entry=${ENTRY:-}
invalidation=${INVALIDATION:-}
take_profit=${TP:-}
rr=$RR
confirmation=$CONFIRMATION
ambiguous=$AMBIGUOUS
risk_ok=$RISK_OK
min_rr=$ACTIVATION_MIN_RR
trigger_file=$TRIGGER_FILE
EOF

if [ "$STATUS" != "ACTIVE" ]; then
  exit 2
fi
