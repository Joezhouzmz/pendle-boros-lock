"""Backtest: buy PT on a volatile asset + short HL perp (floating funding, no lock), hold to expiry. Daily entries at Pendle daily implied APY (indicative, not a quote).
Cost: perp 9 bp + EXTRA for spot in/out and redemption. Capital 1.25x. Also worst adverse price rise for the short."""
import json,urllib.request,urllib.error
def g(u,d=None):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(d).encode() if d else None,headers={'User-Agent':'research/1.0','content-type':'application/json'}),timeout=40))
        except urllib.error.HTTPError as e:
            if e.code!=429: return {'err':e.read()[:160].decode()}
            time.sleep(15)
        except OSError: time.sleep(3)
    return {'err':'timeout'}
HL='https://api.hyperliquid.xyz/info'
import time,datetime as dt,collections,statistics as st,json,math
P='https://api-v2.pendle.finance/core/'
iso=lambda s:int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()); D=86400
KEY={'MON':('MON',30),'KAITO':('KAITO',60),'HYPE':('HYPE',20),'BNB':('BNB',20),'NVDA':('xyz:NVDA',40),'TSLA':('xyz:TSLA',40),'GOOGL':('xyz:GOOGL',40),'STRC':('xyz:STRC',40),'BERA':('BERA',40),'AVAX':('AVAX',30),'SOL':('SOL',30),'SUI':('SUI',30),'ENA':('ENA',40),'SONIC':('S',40),'ETHFI':('ETHFI',40),'EIGEN':('EIGEN',40)}
stable=('USD','usd')
ms=[]
for a in('true','false'): ms+=[dict(m,act=a) for m in g(P+f'v1/markets/all?isActive={a}')['markets']]
sel=collections.defaultdict(list); now=time.time()
for m in ms:
    n=m['name']
    if any(z in n.upper() for z in('BTC','ETH','STONE','AMM LP')) or n=='dnHYPE': continue   # name matches the chain/wrapper, not the exposure
    if any(s in n for s in stable) or iso(m['expiry'])<1743465600: continue
    if 'stables' in (m.get('categoryIds') or []): continue
    for k,(p,c) in KEY.items():
        if k in n.upper() and not (k=='SOL' and 'SOLV' in n.upper()): sel[k].append(m); break
print({k:len(v) for k,v in sel.items()})
def hist(coin,t0):
    out=[];t=t0*1000
    while 1:
        r=g(HL,{'type':'fundingHistory','coin':coin,'startTime':int(t)}); time.sleep(.35)
        if not isinstance(r,list) or not r: break
        out+=[(x['time']//1000,float(x['fundingRate'])*8760) for x in r]
        if len(r)<500: break
        t=r[-1]['time']+1
    return out
allr={}
for k,v in sel.items():
    coin,ex=KEY[k]; H=[]
    for m in v:
        r=g(P+f"v2/{m['chainId']}/markets/{m['address']}/historical-data?time_frame=day"); time.sleep(.25)
        for x in r.get('results',[]):
            t=iso(x['timestamp']); L=(iso(m['expiry'])-t)/D
            if L>=14 and x['impliedApy'] and x['tvl'] and x['tvl']>2e4: H.append((t,iso(m['expiry']),x['impliedApy'],m['name'],x['tvl']))
    if not H: continue
    t0=min(h[0] for h in H); f=hist(coin,t0); day=collections.defaultdict(list)
    for t,x in f: day[t//D].append(x)
    dv={d:st.mean(x) for d,x in day.items()}
    c=g(HL,{'type':'candleSnapshot','req':{'coin':coin,'interval':'1d','startTime':t0*1000,'endTime':int(now*1000)}}); px={x['t']//D//1000:(float(x['c']),float(x['h'])) for x in c} if isinstance(c,list) else {}
    by=collections.defaultdict(list); tot=[]
    for t,T,i,n,tv in H:
        e=min(T,int(now)//D*D); ds=[dv[d] for d in range(t//D,e//D) if d in dv]
        if len(ds)<.9*(e-t)/D or len(ds)<14: continue
        L=(T-t)/D; F=st.mean(ds); net=100*((i-(9+ex)/1e4*365/L)+F)/1.25
        up=max([px[d][1] for d in range(t//D,e//D) if d in px] or [0])/px[t//D][0]-1 if t//D in px else 0
        by[(n,T)].append((net,100*i,100*F,up,T<=now,net*1.25/(1.25+max(0,up-.15)),t)); tot.append(net)
    allr[k]=by
    m1=[st.mean([y[0] for y in x]) for x in by.values()]
    print(f"\n{k} markets {len(by)} days {len(tot)} | net/capital mean over markets {st.mean(m1) if m1 else float('nan'):.1f}%/yr, with top-up capital {st.mean([st.mean([y[5] for y in x]) for x in by.values()]) if by else 0:.1f}, share >4.6%: {sum(x>4.6 for x in m1)}/{len(m1)}")
    for (n,T),x in sorted(by.items(),key=lambda z:z[0][1]): print(f"   {n[:22]:22s} {time.strftime('%y-%m-%d',time.gmtime(T))} {'done' if x[0][4] else 'open'} n {len(x):3d} PT {st.median([y[1] for y in x]):5.1f} funding {st.mean([y[2] for y in x]):+6.1f} net mean {st.mean([y[0] for y in x]):+6.1f} | with top-up capital {st.mean([y[5] for y in x]):+6.1f} | min {min(y[0] for y in x):+6.1f} | price rise vs entry med {st.median([y[3] for y in x]):.0%} max {max(y[3] for y in x):.0%}",flush=True)

json.dump({k:[[n,T,x] for (n,T),x in v.items()] for k,v in allr.items()},open('data/more/pt_carry.json','w'))
