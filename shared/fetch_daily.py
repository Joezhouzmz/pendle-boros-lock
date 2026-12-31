"""Read-only: download Boros daily fixed APR + floating funding for every market (public API, no key)."""
import json, time, urllib.request, urllib.parse, urllib.error
import os
OUT='data/more/'; os.makedirs(OUT,exist_ok=True)
B='https://api-boros.pendle.finance/apis/v1'
def g(p,**k):
    u=B+p+'?'+urllib.parse.urlencode(k)
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research/1.0'}),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503): print(e.code,u,e.read()[:200]); return None
            time.sleep(5*(i+1))
        except OSError: time.sleep(5)
ms={}; tok=None
while True:
    r=g('/markets',limit=200,**({'resumeToken':tok} if tok else {}))
    ms.update({m['marketId']:m for m in r['results']}); tok=r['resumeToken']
    if not tok: break
out=[]
for i,m in sorted(ms.items()):
    nm=m['imData']['name']
    if not any(a in nm for a in('BTC','ETH','HYPE')): continue
    a=g('/markets/ohlcv',marketId=i,timeFrame='1d'); b=g('/indicators',marketId=i,timeFrame='1d',select='u')
    if not a or not b: print('miss',i,nm); continue
    T=m['imData']['maturity']
    out.append(dict(id=i,name=nm,mat=T,tok=m['tokenId'],tf=int(m['config']['takerFee'])/1e18,sf=int(m['extConfig']['settleFeeRate'])/1e18,
        px=[(r['ts'],r['c'],r['v']) for r in a['results'] if r['c'] is not None],
        u=[(r['ts'],r['u']) for r in b['results'] if r.get('u') is not None and r['ts']<=T]))
    time.sleep(.4)
json.dump(out,open(OUT+'boros.json','w')); print(len(ms),len(out))
