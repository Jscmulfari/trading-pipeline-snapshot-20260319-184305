import crypto from 'crypto';

export const API_KEY = process.env.BYBIT_API_KEY || 't1lfH9OnR1W56spJmj';
export const API_SECRET = process.env.BYBIT_API_SECRET || 'x14gmCSpyegx1rJ2sK8cSini0rG8eKOB1QPb';
export const BASE = process.env.BYBIT_BASE_URL || 'https://api-demo.bybit.com';

function sign(payload) {
  return crypto.createHmac('sha256', API_SECRET).update(payload).digest('hex');
}

export async function privatePost(path, bodyObj = {}) {
  const body = JSON.stringify(bodyObj);
  const ts = Date.now().toString();
  const recv = '5000';
  const payload = `${ts}${API_KEY}${recv}${body}`;
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-BAPI-API-KEY': API_KEY,
      'X-BAPI-SIGN': sign(payload),
      'X-BAPI-SIGN-TYPE': '2',
      'X-BAPI-TIMESTAMP': ts,
      'X-BAPI-RECV-WINDOW': recv,
    },
    body,
  });
  return await res.json();
}

export async function privateGet(path, query = {}) {
  const params = new URLSearchParams(query);
  const queryString = params.toString();
  const ts = Date.now().toString();
  const recv = '5000';
  const payload = `${ts}${API_KEY}${recv}${queryString}`;
  const url = `${BASE}${path}${queryString ? `?${queryString}` : ''}`;
  const res = await fetch(url, {
    method: 'GET',
    headers: {
      'X-BAPI-API-KEY': API_KEY,
      'X-BAPI-SIGN': sign(payload),
      'X-BAPI-SIGN-TYPE': '2',
      'X-BAPI-TIMESTAMP': ts,
      'X-BAPI-RECV-WINDOW': recv,
    }
  });
  return await res.json();
}

export async function publicGet(path, query = {}) {
  const params = new URLSearchParams(query);
  const queryString = params.toString();
  const url = `${BASE}${path}${queryString ? `?${queryString}` : ''}`;
  const res = await fetch(url, { method: 'GET' });
  return await res.json();
}
