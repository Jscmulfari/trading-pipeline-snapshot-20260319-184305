#!/usr/bin/env python3
import json
import os
import urllib.request
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
outbox = base / 'notifications' / 'outbox.jsonl'
bridge_dir = base / 'notifications' / 'ntfy-bridge'
bridge_dir.mkdir(parents=True, exist_ok=True)
state_file = bridge_dir / 'state.json'
status_file = bridge_dir / 'status.json'
attempts_file = bridge_dir / 'send-attempts.jsonl'
latest_file = bridge_dir / 'latest-send.json'

ntfy_base = os.environ.get('NTFY_BASE_URL', 'https://ntfy.sh').rstrip('/')
ntfy_topic = os.environ.get('NTFY_TOPIC', '').strip()
ntfy_token = os.environ.get('NTFY_TOKEN', '').strip()

state = {'lastOffset': 0}
if state_file.exists():
    try:
        state = json.loads(state_file.read_text())
    except Exception:
        state = {'lastOffset': 0}

lines = []
if outbox.exists():
    lines = outbox.read_text().splitlines()

new_lines = lines[state.get('lastOffset', 0):]
processed = 0
sent = 0
blocked = 0


def format_event(event_type, payload):
    payload = payload or {}
    if payload.get('report') and payload.get('type') == 'balance_pnl_summary':
        balance = payload.get('currentBalance', 'N/A')
        pnl_total = payload.get('realizedPnlTotal', 'N/A')
        pnl_prev = payload.get('previousDayPnl', 'N/A')
        trades = payload.get('trackedTrades', 'N/A')
        wins = payload.get('wins', 'N/A')
        losses = payload.get('losses', 'N/A')
        win_rate = payload.get('winRate', 'N/A')
        return {
            'title': 'Resumen de balance y PnL',
            'message': f"Balance actual: {balance} USDT\nPnL total realizado: {pnl_total} USDT\nPnL día anterior: {pnl_prev} USDT\nTrades: {trades} | Wins: {wins} | Losses: {losses} | Win rate: {win_rate}%",
            'tags': 'bar_chart,chart_with_upwards_trend,moneybag,memo',
            'priority': 'default'
        }
    if payload.get('report') and payload.get('type') == 'agent_heartbeat':
        agents = payload.get('agents', [])
        failing = [f"{a.get('agentId')}:{a.get('status')}" for a in agents if a.get('status') != 'active']
        failing_text = ', '.join(failing) if failing else 'sin fallos'
        return {
            'title': 'Heartbeat operativo de agentes',
            'message': f"{payload.get('summary', 'N/A')}\nFailing: {failing_text}",
            'tags': 'heartbeat,robot_face,satellite',
            'priority': 'high' if payload.get('down', 0) or payload.get('rateLimited', 0) else 'default'
        }
    if event_type == 'trade_opened':
        return {
            'title': 'Trade abierto',
            'message': f"Símbolo: {payload.get('symbol', 'N/A')}\nOrder ID: {payload.get('orderId', 'N/A')}\nCódigo: {payload.get('retCode', 'N/A')}",
            'tags': 'moneybag,rocket,chart_with_upwards_trend',
            'priority': 'default'
        }
    if event_type == 'trade_closed':
        return {
            'title': 'Trade cerrado',
            'message': f"Símbolo: {payload.get('symbol', 'N/A')}\nMotivo: {payload.get('closeReason', 'N/A')}\nPrecio monitorizado: {payload.get('monitoredPrice', 'N/A')}",
            'tags': 'white_check_mark,chart_with_downwards_trend,ledger',
            'priority': 'high'
        }
    if event_type == 'trade_blocked':
        return {
            'title': 'Trade bloqueado',
            'message': f"Origen: {payload.get('source', 'N/A')}\nRazón: {payload.get('reason', 'N/A')}",
            'tags': 'no_entry,warning,triangular_flag_on_post',
            'priority': 'high'
        }
    if event_type == 'rate_limit':
        return {
            'title': 'Alerta de rate limit',
            'message': f"Fuentes: {payload.get('sources', payload.get('source', 'N/A'))}",
            'tags': 'hourglass_flowing_sand,warning,rotating_light',
            'priority': 'urgent'
        }
    return {
        'title': 'Error crítico',
        'message': f"Origen: {payload.get('source', 'N/A')}\nMensaje: {payload.get('message', payload.get('summary', 'N/A'))}",
        'tags': 'rotating_light,warning,boom',
        'priority': 'urgent'
    }

for line in new_lines:
    if not line.strip():
        continue
    event = json.loads(line)
    formatted = format_event(event.get('eventType'), event.get('payload', {}))
    attempt = {
        'ts': datetime.now(UTC).isoformat(),
        'eventType': event.get('eventType'),
        'payload': event.get('payload', {}),
        'formatted': formatted,
        'ntfyBaseUrl': ntfy_base,
        'topicConfigured': bool(ntfy_topic),
        'tokenConfigured': bool(ntfy_token),
        'sent': False,
        'status': 'blocked'
    }

    if ntfy_topic:
        body = formatted['message'].encode('utf-8')
        req = urllib.request.Request(
            f"{ntfy_base}/{ntfy_topic}",
            data=body,
            headers={
                'Title': formatted['title'],
                'Tags': formatted['tags'],
                'Priority': formatted['priority']
            }
        )
        if ntfy_token:
            req.add_header('Authorization', f'Bearer {ntfy_token}')
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                attempt['sent'] = 200 <= getattr(resp, 'status', 200) < 300
                attempt['status'] = 'sent' if attempt['sent'] else 'http_error'
                attempt['httpStatus'] = getattr(resp, 'status', 200)
        except Exception as e:
            attempt['status'] = 'error'
            attempt['error'] = str(e)
    else:
        attempt['status'] = 'blocked_missing_NTFY_TOPIC'
        blocked += 1

    if attempt.get('sent'):
        sent += 1

    with attempts_file.open('a') as f:
        f.write(json.dumps(attempt, ensure_ascii=False) + '\n')
    latest_file.write_text(json.dumps(attempt, indent=2, ensure_ascii=False))
    processed += 1

state['lastOffset'] = len(lines)
state_file.write_text(json.dumps(state, indent=2))
status_file.write_text(json.dumps({
    'updatedAt': datetime.now(UTC).isoformat(),
    'processed': processed,
    'sent': sent,
    'blocked': blocked,
    'ntfyBaseUrl': ntfy_base,
    'topicConfigured': bool(ntfy_topic),
    'tokenConfigured': bool(ntfy_token),
    'requiredEnv': ['NTFY_TOPIC'],
    'optionalEnv': ['NTFY_BASE_URL', 'NTFY_TOKEN']
}, indent=2))
print(status_file)
