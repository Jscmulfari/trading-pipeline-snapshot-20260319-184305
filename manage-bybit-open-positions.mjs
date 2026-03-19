import fs from 'fs';
import path from 'path';
import { execFileSync } from 'node:child_process';
import { privatePost, publicGet } from './bybit-api.mjs';

const base = '/root/.openclaw/workspace/trading-pipeline';
const openTradesPath = path.join(base, 'open-trades.json');
const managementDir = path.join(base, 'management');
const reportPath = path.join(managementDir, 'bybit-monitor-report.json');
const proximityPath = path.join(managementDir, 'proximity-events.jsonl');
const closeLogPath = path.join(base, 'closed-trades.jsonl');
const learningLogPath = path.join(base, 'learning-log.jsonl');
fs.mkdirSync(managementDir, { recursive: true });

function emit(eventType, payload) {
  try {
    execFileSync('/root/.openclaw/workspace/trading-pipeline/emit-event.sh', [eventType, JSON.stringify(payload)], { stdio: 'ignore' });
  } catch {}
}

function enrichOpenTrades() {
  try {
    execFileSync('python3', ['/root/.openclaw/workspace/trading-pipeline/enrich-open-trades.py'], { stdio: 'ignore' });
  } catch {}
}

enrichOpenTrades();
const openTrades = fs.existsSync(openTradesPath) ? JSON.parse(fs.readFileSync(openTradesPath, 'utf8')) : [];
const current = [];
const remaining = [];
let successfulCloses = 0;
let failedCloses = 0;
let holds = 0;
let nearTakeProfitCount = 0;
let nearStopLossCount = 0;

async function getLastPrice(symbol) {
  const data = await publicGet('/v5/market/tickers', { category: 'linear', symbol });
  const item = data?.result?.list?.[0] || {};
  return Number(item.lastPrice || 0);
}

function pctDistance(from, to) {
  if (!from || !to) return null;
  return Number((Math.abs((to - from) / from) * 100).toFixed(4));
}

for (const trade of openTrades) {
  const symbol = trade.symbol;
  const price = await getLastPrice(symbol);
  const tp = Number(trade.takeProfit || 0);
  const sl = Number(trade.stopLoss || 0);
  const hasTp = tp > 0;
  const hasSl = sl > 0;
  const distanceToTakeProfitPct = hasTp ? pctDistance(price, tp) : null;
  const distanceToStopLossPct = hasSl ? pctDistance(price, sl) : null;
  const nearTakeProfit = distanceToTakeProfitPct !== null && distanceToTakeProfitPct <= 0.25;
  const nearStopLoss = distanceToStopLossPct !== null && distanceToStopLossPct <= 0.25;
  if (nearTakeProfit) nearTakeProfitCount += 1;
  if (nearStopLoss) nearStopLossCount += 1;

  if (nearTakeProfit || nearStopLoss) {
    const proximity = {
      ts: new Date().toISOString(),
      tradeId: trade.tradeId,
      symbol,
      monitoredPrice: price,
      distanceToTakeProfitPct,
      distanceToStopLossPct,
      nearTakeProfit,
      nearStopLoss
    };
    fs.appendFileSync(proximityPath, `${JSON.stringify(proximity)}\n`);
    emit('critical_error', {
      report: true,
      type: 'position_proximity',
      symbol,
      tradeId: trade.tradeId,
      monitoredPrice: price,
      distanceToTakeProfitPct,
      distanceToStopLossPct,
      nearTakeProfit,
      nearStopLoss
    });
  }

  let action = 'HOLD';
  let closeResponse = null;

  if (trade.status === 'OPEN' && (hasTp || hasSl)) {
    if (trade.side === 'Buy' && hasTp && price >= tp) action = 'CLOSE_TP';
    else if (trade.side === 'Buy' && hasSl && price <= sl) action = 'CLOSE_SL';
    else if (trade.side === 'Sell' && hasTp && price <= tp) action = 'CLOSE_TP';
    else if (trade.side === 'Sell' && hasSl && price >= sl) action = 'CLOSE_SL';
  }

  if (action.startsWith('CLOSE_')) {
    closeResponse = await privatePost('/v5/order/create', {
      category: 'linear',
      symbol,
      side: trade.side === 'Buy' ? 'Sell' : 'Buy',
      orderType: 'Market',
      qty: String(trade.qty),
      reduceOnly: true,
      closeOnTrigger: true,
      positionIdx: trade.positionIdx ?? 1
    });
    const closeConfirmed = (closeResponse?.retCode === 0);
    const closed = {
      tradeId: trade.tradeId,
      symbol,
      side: trade.side,
      qty: trade.qty,
      entry: trade.entry,
      takeProfit: trade.takeProfit,
      stopLoss: trade.stopLoss,
      closeReason: action,
      closeResponse,
      monitoredPrice: price,
      openedAt: trade.openedAt || null,
      closedAt: new Date().toISOString(),
      source: trade.source || 'monitor'
    };
    fs.appendFileSync(closeLogPath, `${JSON.stringify(closed)}\n`);
    fs.appendFileSync(learningLogPath, `${JSON.stringify({ tradeId: trade.tradeId, lesson: `close logic ${action.toLowerCase()} executed`, loggedAt: new Date().toISOString() })}\n`);
    emit('trade_closed', { tradeId: trade.tradeId, symbol, closeReason: action, monitoredPrice: price, closeRetCode: closeResponse?.retCode ?? null });
    if (closeConfirmed) {
      successfulCloses += 1;
    } else {
      failedCloses += 1;
      remaining.push(trade);
    }
  } else {
    holds += 1;
    remaining.push(trade);
  }

  current.push({
    tradeId: trade.tradeId,
    symbol,
    status: trade.status,
    monitoredPrice: price,
    takeProfit: trade.takeProfit,
    stopLoss: trade.stopLoss,
    hasTakeProfit: hasTp,
    hasStopLoss: hasSl,
    distanceToTakeProfitPct,
    distanceToStopLossPct,
    nearTakeProfit,
    nearStopLoss,
    action,
    closeRetCode: closeResponse?.retCode ?? null,
    closeResponse
  });
}

fs.writeFileSync(openTradesPath, JSON.stringify(remaining, null, 2));
fs.writeFileSync(reportPath, JSON.stringify({
  ts: new Date().toISOString(),
  totals: {
    openTradesSeen: openTrades.length,
    successfulCloses,
    failedCloses,
    holds,
    remainingOpenTrades: remaining.length,
    nearTakeProfitCount,
    nearStopLossCount
  },
  managed: current
}, null, 2));
console.log(reportPath);
