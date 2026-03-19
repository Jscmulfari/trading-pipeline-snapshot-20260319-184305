import time, hmac, hashlib, json, urllib.request, ssl, os
API_KEY='t1lfH9OnR1W56spJmj'
API_SECRET='x14gmCSpyegx1rJ2sK8cSini0rG8eKOB1QPb'
BASE='https://api-demo.bybit.com'
ctx=ssl.create_default_context()

def sign(ts, recv, body=''):
    origin = str(ts) + API_KEY + str(recv) + body
    return hmac.new(API_SECRET.encode(), origin.encode(), hashlib.sha256).hexdigest()

def post(path, payload):
    body=json.dumps(payload,separators=(',',':'))
    ts=int(time.time()*1000)
    recv=5000
    req=urllib.request.Request(BASE+path, data=body.encode(), headers={
        'Content-Type':'application/json',
        'X-BAPI-API-KEY':API_KEY,
        'X-BAPI-SIGN':sign(ts,recv,body),
        'X-BAPI-SIGN-TYPE':'2',
        'X-BAPI-TIMESTAMP':str(ts),
        'X-BAPI-RECV-WINDOW':str(recv),
        'User-Agent':'Mozilla/5.0',
    })
    try:
        with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        if hasattr(e,'read'):
            return json.loads(e.read().decode())
        raise

def get(path, query=''):
    ts=int(time.time()*1000)
    recv=5000
    req=urllib.request.Request(BASE+path+('?' + query if query else ''), headers={
        'X-BAPI-API-KEY':API_KEY,
        'X-BAPI-SIGN':sign(ts,recv,query),
        'X-BAPI-SIGN-TYPE':'2',
        'X-BAPI-TIMESTAMP':str(ts),
        'X-BAPI-RECV-WINDOW':str(recv),
        'User-Agent':'Mozilla/5.0',
    })
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return json.loads(r.read().decode())

# detect position mode / try safest combinations using tiny test order
results=[]
base_payload={
  'category':'linear',
  'symbol':'BTCUSDT',
  'side':'Buy',
  'orderType':'Market',
  'qty':'0.001',
  'timeInForce':'IOC',
  'reduceOnly':False
}
# try omitted positionIdx first, then 0,1,2
for label, extra in [('omit',{}),('idx0',{'positionIdx':0}),('idx1',{'positionIdx':1}),('idx2',{'positionIdx':2})]:
    payload=base_payload | extra
    res=post('/v5/order/create', payload)
    results.append({'attempt':label,'payload':payload,'response':res})
    # success or any error other than position mode mismatch break if success
    if res.get('retCode') == 0:
        break

out={
  'ts': int(time.time()),
  'wallet': get('/v5/account/wallet-balance','accountType=UNIFIED'),
  'attempts': results,
}
run='/root/.openclaw/workspace/trading-pipeline/bybit/bybit-demo-order.json'
with open(run,'w') as f: json.dump(out,f,indent=2)
print(json.dumps(out,indent=2))
