import fs from 'fs';
import path from 'path';
import { privateGet, publicGet } from './bybit-api.mjs';

const base = '/root/.openclaw/workspace/trading-pipeline';
const openTradesPath = path.join(base, 'open-trades.json');
const managementDir = path.join(base, 'management');
const reportPath = path.join(managementDir, 'bybit-sync-report.json');
const snapshotPath = path.join(managementDir, 'last-open-trades-snapshot.json');
const closedLogPath = path.join(base, 'closed-trades.jsonl');
fs.mkdirSync(managementDir, { recursive: true });

const symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'ZECUSDT'];
const existing = fs.existsSync(openTradesPath) ? JSON.parse(fs.readFileSync(openTradesPath, 'utf8')) : [];
const existingMap = new Map(existing.map((t) => [`${t.symbol}:${t.side}:${t.positionIdx}`, t]));
const synced = [];
let reconciled = 0;
let preservedLevels = 0;
let confirmedClosedCount = 0;

async function getLastPrice(symbol) {
  try {
    const data = await publicGet('/v5/market/tickers', { category: 'linear', symbol });
    const item = data?.result?.list?.[0] || {};
    return Number(item.lastPrice || 0);
  } catch {
    return 0;
  }
}

for (const symbol of symbols) {
  const data = await privateGet('/v5/position/list', { category: 'linear', symbol });
  const list = data?.result?.list || [];
  for (const item of list) {
    const size = Number(item.size || 0);
    if (!size) continue;
    const side = item.side === 'Sell' ? 'Sell' : 'Buy';
    const positionIdx = Number(item.positionIdx || 0);
    const key = `${symbol}:${side}:${positionIdx}`;
    const prior = existingMap.get(key) || {};
    const entry = Number(item.avgPrice || item.entryPrice || prior.entry || 0);
    const takeProfit = Number(item.takeProfit || prior.takeProfit || 0);
    const stopLoss = Number(item.stopLoss || prior.stopLoss || 0);
    if (prior.tradeId) reconciled += 1;
    if ((prior.takeProfit || 0) > 0 || (prior.stopLoss || 0) > 0) preservedLevels += 1;
    const trade = {
      tradeId: prior.tradeId || `bybit-${symbol}-${positionIdx}`,
      orderId: prior.orderId || null,
      symbol,
      side,
      entry,
      takeProfit,
      stopLoss,
      qty: size,
      positionIdx,
      status: 'OPEN',
      source: prior.source || 'bybit-sync',
      openedAt: prior.openedAt || null,
      riskTier: prior.riskTier || 'balanced',
      syncedAt: new Date().toISOString()
    };
    synced.push(trade);
  }
}

const syncedKeys = new Set(synced.map((t) => `${t.symbol}:${t.side}:${t.positionIdx}`));
for (const prior of existing) {
  const key = `${prior.symbol}:${prior.side}:${prior.positionIdx}`;
  if (!syncedKeys.has(key)) {
    const bestExitPrice = await getLastPrice(prior.symbol);
    const closed = {
      tradeId: prior.tradeId,
      symbol: prior.symbol,
      side: prior.side,
      qty: prior.qty,
      entry: prior.entry,
      takeProfit: prior.takeProfit,
      stopLoss: prior.stopLoss,
      exitPrice: bestExitPrice || prior.entry,
      closeReason: 'CLOSE_CONFIRMED_SYNC',
      closeResponse: { retCode: 0, retMsg: 'CONFIRMED_BY_SYNC_NO_OPEN_POSITION' },
      monitoredPrice: bestExitPrice || prior.entry,
      openedAt: prior.openedAt || null,
      closedAt: new Date().toISOString(),
      source: prior.source || 'bybit-sync'
    };
    fs.appendFileSync(closedLogPath, `${JSON.stringify(closed)}\n`);
    confirmedClosedCount += 1;
  }
}

fs.writeFileSync(openTradesPath, JSON.stringify(synced, null, 2));
fs.writeFileSync(snapshotPath, JSON.stringify(synced, null, 2));
fs.writeFileSync(reportPath, JSON.stringify({ ts: new Date().toISOString(), syncedCount: synced.length, reconciledCount: reconciled, preservedLevelsCount: preservedLevels, confirmedClosedCount, trades: synced }, null, 2));
console.log(reportPath);
