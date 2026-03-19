import fs from 'fs';
import crypto from 'crypto';
import { execFileSync } from 'node:child_process';

const API_KEY = 't1lfH9OnR1W56spJmj';
const API_SECRET = 'x14gmCSpyegx1rJ2sK8cSini0rG8eKOB1QPb';
const BASE = 'https://api-demo.bybit.com';

function sign(ts, recv, body='') {
  return crypto.createHmac('sha256', API_SECRET).update(`${ts}${API_KEY}${recv}${body}`).digest('hex');
}

async function post(path, payload) {
  const body = JSON.stringify(payload);
  const ts = Date.now().toString();
  const recv = '5000';
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-BAPI-API-KEY': API_KEY,
      'X-BAPI-SIGN': sign(ts, recv, body),
      'X-BAPI-SIGN-TYPE': '2',
      'X-BAPI-TIMESTAMP': ts,
      'X-BAPI-RECV-WINDOW': recv,
    },
    body,
  });
  return await res.json();
}

async function publicGet(path, query = {}) {
  const params = new URLSearchParams(query);
  const url = `${BASE}${path}?${params.toString()}`;
  const res = await fetch(url, { method: 'GET' });
  return await res.json();
}

async function enrichTrigger(trigger) {
  if (Number(trigger.entry || 0) > 0) return trigger;
  const data = await publicGet('/v5/market/tickers', { category: 'linear', symbol: trigger.symbol || 'BTCUSDT' });
  const item = data?.result?.list?.[0] || {};
  const lastPrice = Number(item.lastPrice || 0);
  if (lastPrice > 0) {
    trigger.entry = lastPrice;
    if (!trigger.takeProfit) trigger.takeProfit = Number((lastPrice * 1.006).toFixed(2));
    if (!trigger.stopLoss) trigger.stopLoss = Number((lastPrice * 0.997).toFixed(2));
  }
  return trigger;
}

function applyRiskTier(triggerPath) {
  try {
    execFileSync('python3', ['./apply-risk-tier.py', triggerPath], { cwd: '/root/.openclaw/workspace/trading-pipeline', stdio: 'ignore' });
  } catch {}
}

function persistOpenTrade(trigger, payload, response) {
  if ((response?.retCode ?? -1) !== 0) return;
  const openTradesPath = './open-trades.json';
  const current = fs.existsSync(openTradesPath) ? JSON.parse(fs.readFileSync(openTradesPath, 'utf8')) : [];
  const trade = {
    tradeId: response?.result?.orderId || `open-${Date.now()}`,
    orderId: response?.result?.orderId || null,
    symbol: payload.symbol,
    side: payload.side,
    entry: Number(trigger.entry || 0),
    takeProfit: Number(trigger.takeProfit || 0),
    stopLoss: Number(trigger.stopLoss || 0),
    qty: Number(payload.qty || 0),
    positionIdx: Number(payload.positionIdx ?? 1),
    status: 'OPEN',
    source: 'bybit-demo-order',
    openedAt: new Date().toISOString(),
    riskTier: trigger.riskTier || 'balanced',
    tierDecision: trigger.tierDecision || 'approve'
  };
  const deduped = current.filter((x) => x.tradeId !== trade.tradeId);
  deduped.push(trade);
  fs.writeFileSync(openTradesPath, JSON.stringify(deduped, null, 2));
}

const arg = process.argv.indexOf('--from-file');
const triggerPath = arg !== -1 ? process.argv[arg+1] : './sample-bybit-demo-trigger.json';
let trigger = JSON.parse(fs.readFileSync(triggerPath, 'utf8'));
trigger = await enrichTrigger(trigger);
fs.writeFileSync(triggerPath, JSON.stringify(trigger, null, 2));
applyRiskTier(triggerPath);
trigger = JSON.parse(fs.readFileSync(triggerPath, 'utf8'));
const runId = new Date().toISOString().replace(/[:.]/g,'-');
const runDir = `./runs/${runId}`;
fs.mkdirSync(runDir, { recursive: true });

let out;
if (!trigger.tierAccepted) {
  out = { ts: Date.now(), trigger, payload: null, response: { retCode: 30001, retMsg: 'BLOCKED_BY_RISK_TIER' } };
} else {
  const payload = {
    category: 'linear',
    symbol: trigger.symbol || 'BTCUSDT',
    side: trigger.side || 'Buy',
    orderType: trigger.orderType || 'Market',
    qty: String(trigger.qty || '0.001'),
    timeInForce: trigger.timeInForce || 'IOC',
    reduceOnly: false,
    positionIdx: trigger.positionIdx ?? 1,
  };
  const response = await post('/v5/order/create', payload);
  out = { ts: Date.now(), trigger, payload, response };
  persistOpenTrade(trigger, payload, response);
}

fs.writeFileSync(`${runDir}/bybit-demo-order.json`, JSON.stringify(out, null, 2));
fs.mkdirSync('./ledger', { recursive: true });
fs.writeFileSync('./ledger/latest-bybit-demo-order.json', JSON.stringify(out, null, 2));
fs.appendFileSync('./ledger/bybit-demo-orders.jsonl', JSON.stringify(out) + '\n');
console.log(JSON.stringify(out, null, 2));
