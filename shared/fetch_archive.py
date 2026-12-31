"""Read-only: download small Boros archive files (hourly best bid/ask, funding history, dated-futures premium), Pendle sUSDe history."""
import json, os, time, urllib.request, urllib.error, concurrent.futures as cf
B='https://historical-data.boros.finance/'; O='data/more/arch/'; os.makedirs(O,exist_ok=True)
def get(u):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research/1.0'}),timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503): raise
            time.sleep(4*(i+1))
        except OSError: time.sleep(4)
    raise RuntimeError(u)
fs=[f['path'] for f in json.loads(get(B+'files.json'))]
w=[p for p in fs if p.startswith(('market-data/','funding-rate/')) or (p.startswith('futures-premium/') and p.split('/')[1].split('-')[0] in('deribit','binance','bybit','cme') and p.split('/')[1].split('-')[1] in('BTC','ETH','SOL','XRP','BZ','CL') and p.split('-')[-1][:4] in('2025','2026','2027'))]
def one(p):
    fn=O+p.replace('/','__')
    if not os.path.exists(fn):
        d=get(B+urllib.request.quote(p)); open(fn+'.tmp','wb').write(d); os.replace(fn+'.tmp',fn)
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(one,w))
print(len(w),'files')
ms={}; tok=None
while True:
    r=json.loads(get('https://api-boros.pendle.finance/apis/v1/markets?limit=200'+(f'&resumeToken={tok}' if tok else '')))
    ms.update({m['marketId']:m for m in r['results']}); tok=r.get('resumeToken')
    if not tok: break
json.dump(list(ms.values()),open(O+'markets.json','w')); print(len(ms),'markets')
