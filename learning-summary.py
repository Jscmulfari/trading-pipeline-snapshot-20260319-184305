#!/usr/bin/env python3
import json
from pathlib import Path

base = Path('/root/.openclaw/workspace/trading-pipeline')
learning_file = base / 'learning-log.jsonl'
out_dir = base / 'management'
out_dir.mkdir(parents=True, exist_ok=True)
out_file = out_dir / 'learning-summary.json'

entries = []
if learning_file.exists():
    entries = [json.loads(line) for line in learning_file.read_text().splitlines() if line.strip()]

summary = {
    'learningEvents': len(entries),
    'latestLesson': entries[-1]['lesson'] if entries else None,
    'latestTradeId': entries[-1]['tradeId'] if entries else None
}
out_file.write_text(json.dumps(summary, indent=2))
print(out_file)
