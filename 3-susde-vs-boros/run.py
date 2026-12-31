"""sUSDe on Pendle vs Boros. 1) sUSDe yield vs BTC/ETH funding. 2) daily entries, held to Pendle expiry:
 long = buy YT (pay implied, get 95% of realised yield) + sell Boros fixed x beta; opposite = buy PT + buy Boros fixed x beta vs simply holding sUSDe."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('shared', '4-two-collaterals')]
from lib import *
import urllib.request, datetime as dt, time
def g(u):
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research/1.0'}),timeout=40))
        except OSError: time.sleep(3)
    raise RuntimeError(u)
P='https://api-v2.pendle.finance/core/'
iso=lambda s:int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
y={iso(r['timestamp'])//DAY:r['apyBase'] or r['apy'] for r in g('https://yields.llama.fi/chart/66985a81-9c51-46ca-9977-42b4fe7bc6df')['data']}
y={d:v/100 for d,v in y.items() if v is not None}
F={c:Avg(fund(c)) for c in('Binance-BTC','Binance-ETH','Hyperliquid-BTC','Hyperliquid-ETH')}
W=sorted(set(d//7 for d in y if d*DAY>1735689600)); X=[];Y=[]
def mix(a,b):
    z=[F[c].mean(a,b) for c in('Binance-BTC','Binance-ETH')]; return None if None in z else sum(z)/2
for w in W:
    s=[y[d] for d in range(w*7,w*7+7) if d in y]; f=mix((w*7-7)*DAY,w*7*DAY)
    if s and f is not None: X.append(f);Y.append(st.mean(s))
def ols(X,Y):
    mx,my=st.mean(X),st.mean(Y); b=sum((a-mx)*(c-my) for a,c in zip(X,Y))/sum((a-mx)**2 for a in X); r=sum((a-mx)*(c-my) for a,c in zip(X,Y))/math.sqrt(sum((a-mx)**2 for a in X)*sum((c-my)**2 for c in Y)); return b,my-b*mx,r
b,a,r=ols(X,Y); print(f"weekly 2025+: sUSDe = {100*a:.2f}% + {b:.2f} x funding(prev week, Binance BTC/ETH), corr {r:.2f}, n {len(X)}")
h=len(X)*2//3; print('last third:',[round(v,3) for v in ols(X[h:],Y[h:])]); BETA=b
mk=[]
for act in('true','false'):
    for m in g(P+f'v1/markets/all?isActive={act}')['markets']:
        if m['name']=='sUSDe' and iso(m['expiry'])>1756684800: mk.append(m)
print(len(mk),'sUSDe markets')
Q={i:{} for i,k in I.items() if k['venue'] in('Binance','Hyperliquid') and k['coin'] in('BTC','ETH') and not k['spread']}
for i in Q:
    for r_ in quotes(i):
        if r_[0]%DAY>=43200 and r_[1] is not None and r_[2] is not None: Q[i].setdefault(r_[0]//DAY,(r_[1],r_[2]))
res=[];now=max(y)
for m in mk:
    T=iso(m['expiry']); H=g(P+f"v2/{m['chainId']}/markets/{m['address']}/historical-data?time_frame=day")['results']; time.sleep(.3)
    for r_ in H:
        t0=iso(r_['timestamp']); d=t0//DAY; left=(T-t0)/DAY; i=r_['impliedApy']
        if not 14<=left<=200 or not i or (r_['tvl'] or 0)<3e5: continue
        legs={}
        for ven in('Binance','Hyperliquid'):
            z=[]
            for c in('BTC','ETH'):
                cand=[(abs(k['T']-T),k_,Q[k_][d]) for k_,k in I.items() if k_ in Q and k['venue']==ven and k['coin']==c and d in Q[k_] and k['T']-t0>10*DAY]
                if cand: x=min(cand); z.append((x[2],I[x[1]]['fee'],x[1]))
            if len(z)==2: legs[ven]=z
        if not legs: continue
        real=None
        if T<=now*DAY: 
            s=[y[k] for k in range(d,T//DAY) if k in y]
            if len(s)>.8*left: real=st.mean(s)
        o=dict(t=t0,T=T,left=left,i=i,real=real,chain=m['chainId'],liq=r_['tvl'])
        for ven,z in legs.items():
            fr=[F[ven+'-'+c].mean(t0,min(T,I[x[2]]['T'])) for c,x in zip(('BTC','ETH'),z)] if real is not None else [None]*2
            bid=st.mean(x[0][0]-x[1] for x in z); ask=st.mean(x[0][1]+x[1] for x in z)
            o[ven]=(bid,ask,None if None in fr else st.mean(fr))
        res.append(o)
json.dump(res,open('data/more/susde.json','w'))
print('days',len(res),'matured',sum(o['real'] is not None for o in res))
for ven in('Binance','Hyperliquid'):
    r=[o for o in res if ven in o]; print('==',ven,'n',len(r),'corr(PT implied, Boros fixed)',round(ols([o[ven][0] for o in r],[o['i'] for o in r])[2],2),'median implied %.2f fixed %.2f'%(100*st.median(o['i'] for o in r),100*st.median(o[ven][0] for o in r)))
    for beta in(0,.5,BETA,1):
        L=collections.defaultdict(list);S=collections.defaultdict(list)
        for o in r:
            if o['real'] is None or o[ven][2] is None: continue
            b_,a_,f=o[ven]; k=month(o['T'])
            L[k].append(100*(.95*o['real']-o['i']-.0015+beta*(b_-f)))
            S[k].append(100*(o['i']-.0015-o['real']+beta*(f-a_)))
        l=[st.mean(v) for v in L.values()]; s=[st.mean(v) for v in S.values()]
        print(f" beta {beta:.2f}: YT+sell Boros mean {st.mean(l):+.2f}pp t={t(l):+.2f} win {sum(x>0 for x in l)}/{len(l)} | PT+buy Boros vs holding sUSDe {st.mean(s):+.2f}pp t={t(s):+.2f} win {sum(x>0 for x in s)}/{len(s)}", {k:round(st.mean(v),1) for k,v in sorted(L.items())} if beta==BETA else '')
    # signal: residual of implied vs model at Boros fixed
    z=[(100*(o['i']-(a+BETA*o[ven][0])),100*(.95*o['real']-o['i']-.0015+BETA*(o[ven][0]-o[ven][2])),month(o['T'])) for o in r if o['real'] is not None and o[ven][2] is not None]
    z.sort(); n=len(z)//4
    for nm,x in(('cheapest quarter (buy YT)',z[:n]),('richest quarter',z[-n:])):
        c=collections.defaultdict(list); [c[v[2]].append(v[1]) for v in x]; print('  ',nm,'signal med %.2f'%st.median([v[0] for v in x]),'YT-side P&L %.2fpp'%st.mean([v[1] for v in x]),'months',{k:round(st.mean(v),1) for k,v in c.items()})
last=max(o['t'] for o in res)
for o in res:
    if o['t']==last: print('now',o['chain'],round(o['left']),'d implied %.2f'%(100*o['i']),{v:'model %.2f'%(100*(a+BETA*o[v][0])) for v in('Binance','Hyperliquid') if v in o})
