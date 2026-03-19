#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path
from datetime import datetime, UTC

base = Path('/root/.openclaw/workspace/trading-pipeline')
out_dir = base / 'reports'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'agent-heartbeat.json'

agents = [
    ('trading-agent-1', 'Market'),
    ('trading-agent-2', 'Strategy'),
    ('trading-agent-3', 'Risk'),
    ('trading-agent-4', 'Execution'),
    ('trading-agent-5', 'Review')
]


def run(cmd, timeout=30):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def probe_agent(agent_id):
    try:
        res = run(['docker', 'exec', agent_id, 'sh', '-lc', 'timeout 45 openclaw agent --agent main --local --message "Responde solo: OK"'], timeout=60)
        text = ((res.stdout or '') + '\n' + (res.stderr or '')).strip()
    except Exception as e:
        return 'down', f'probe_exception:{type(e).__name__}', []

    evidence = [line for line in text.splitlines() if line.strip()][-3:]
    low = text.lower()
    if 'api rate limit reached' in low or 'rate limit' in low:
        return 'rate_limited', 'api_rate_limit', evidence
    if 'ok' in low:
        return 'active', 'probe_ok', evidence
    return 'down', 'probe_failed', evidence


def main():
    try:
        docker_ps = run(['docker', 'ps', '--format', '{{.Names}}']).stdout.splitlines()
        docker_available = True
    except Exception:
        docker_ps = []
        docker_available = False

    active = 0
    rate_limited = 0
    results = []

    for agent_id, role in agents:
        if not docker_available:
            status, reason, evidence = 'down', 'docker_unavailable', []
        elif agent_id not in docker_ps:
            status, reason, evidence = 'down', 'container_not_running', []
        else:
            status, reason, evidence = probe_agent(agent_id)

        if status == 'active':
            active += 1
        elif status == 'rate_limited':
            rate_limited += 1

        results.append({
            'agentId': agent_id,
            'role': role,
            'status': status,
            'reason': reason,
            'evidence': evidence
        })

    down = sum(1 for r in results if r['status'] == 'down')
    summary = f'OK {active}/5 activos' if active == 5 and rate_limited == 0 and down == 0 else f'Activos {active}/5; rate_limited {rate_limited}; down {down}'
    report = {
        'ts': datetime.now(UTC).isoformat(),
        'reportType': 'agent_heartbeat',
        'healthcheckMode': 'host_docker_exec_probe',
        'dockerAvailable': docker_available,
        'summary': summary,
        'active': active,
        'rateLimited': rate_limited,
        'down': down,
        'agents': results
    }
    out_file.write_text(json.dumps(report, indent=2))
    print(out_file)


if __name__ == '__main__':
    main()
