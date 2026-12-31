"""Small-coin Boros markets. (a) cross-venue lock at executable bid/ask, (b) fixed bid/ask vs realised funding, (c) spot + short perp + Boros. Daily entry at first quote after 12:00 UTC."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('shared', '4-two-collaterals')]
from lib import *
FN={'KuCoin':'Kucoin'}
FA={}
def favg(k):
    n=FN.get(k['venue'],k['venue'])+'-'+k['coin']
    if n not in FA:
        x=fund(n); FA[n]=Avg(x) if x else None
    return FA[n]
def daily(i):
    d={}
    for ts,b,a,mk,oi,_ in quotes(i):
        if ts%DAY>=43200 and ts//DAY not in d and b is not None and a is not None and a>b: d[ts//DAY]=(ts,b,a,oi)
    return d
S={i:k for i,k in I.items() if not k['spread']}
BIG=('BTC','ETH','HYPE'); D={}
if __name__=='__main__':
    print('== (b) fixed vs realised, held to maturity, >=5 days left; pp annualised after Boros fee; and return on notional in bp')
    agg=collections.defaultdict(lambda:collections.defaultdict(lambda:([],[],[],[])))
    for i,k in S.items():
        if k['coin'] in BIG and 0: continue
        D[i]=daily(i); f=favg(k)
        if not f: print('nofund',k['name']); continue
        for ts,b,a,oi in D[i].values():
            T=(k['T']-ts)/YR
            if T*365<5: continue
            r=f.mean(ts,k['T'])
            if r is None: continue
            g=agg[k['coin']][month(k['T'])]
            g[0].append(100*(b-r-k['fee'])); g[1].append(100*(r-a-k['fee'])); g[2].append(100*(a-b)); g[3].append((b-r-k['fee'])*T*1e4)
    for c,m in sorted(agg.items()):
        s=[st.mean(v[0]) for v in m.values()]; l=[st.mean(v[1]) for v in m.values()]; n=sum(len(v[0]) for v in m.values()); sp=st.median([x for v in m.values() for x in v[2]])
        print(f"{c:9s} maturities {len(m):2d} days {n:4d} spread med {sp:5.2f}pp | sell fixed {st.mean(s):+6.2f} t={t(s):+.2f} | buy fixed {st.mean(l):+6.2f} t={t(l):+.2f} | win months sell {sum(x>0 for x in s)}/{len(s)} buy {sum(x>0 for x in l)}/{len(l)}")
        if c not in BIG: print('      buy by month',{k:round(st.mean(v[1]),1) for k,v in sorted(m.items())})
    print('== (a) cross-venue lock')
    g=collections.defaultdict(list)
    for i,k in S.items(): g[(k['coin'],k['T']//DAY)].append(i)
    res=collections.defaultdict(list)
    for (c,_),v in g.items():
        for x in v:
            for y in v:
                if I[x]['venue']==I[y]['venue']: continue
                for d,(ts,b,a,oi) in D[x].items():
                    o=D[y].get(d)
                    if not o: continue
                    T=(I[x]['T']-ts)/YR
                    if T*365<5: continue
                    e=(b-o[2]-I[x]['fee']-I[y]['fee'])*T*1e4
                    if e>0: pass
                    res[(c,I[x]['venue'],I[y]['venue'])].append((e-19,e-7,T*365,b-o[2],min(oi,o[3]),d,I[x]['name']))
    best=[]
    for k,v in sorted(res.items()):
        tk=[x[0]/x[2]*365/100/.7 for x in v if x[2]>=20]; mk=[x[1]/x[2]*365/100/.7 for x in v if x[2]>=20]
        if not tk: continue
        if q(mk,.95)<=0 : continue
        print(k,f"days {len(tk)} gap med {100*st.median([x[3] for x in v]):.2f}pp | yr% on capital taker med {st.median(tk):.1f} p95 {q(tk,.95):.1f} >=10%: {sum(x>=10 for x in tk)/len(tk):.0%} | maker med {st.median(mk):.1f} >=10%: {sum(x>=10 for x in mk)/len(mk):.0%} | minOI med {st.median([x[4] for x in v]):.0f}")
        best+=[(x[0],x) + k for x in v]
    best.sort(key=lambda z:-z[0]); print('top net bp on notional:'); 
    for z in best[:12]: print([round(y,3) if isinstance(y,float) else y for y in z[1]],z[2:])
    print('== (c) spot(7bp x2)+HL perp(4.5x2)+Boros short, held; capital 1.25')
    for c in('BNB','SOL','XRP','XAU','HYPE','BTC','ETH'):
        for ven in('Hyperliquid','Binance','Lighter','Bybit'):
            r=[]
            for i,k in S.items():
                if k['coin']==c and k['venue']==ven:
                    for ts,b,a,oi in D[i].values():
                        d=(k['T']-ts)/DAY
                        if d>=20: r.append((100*(b-k['fee'])-23/100*365/d)/1.25)
            if r: print(c,ven,len(r),f"med {st.median(r):.1f} p95 {q(r,.95):.1f} max {max(r):.1f} >=10%: {sum(x>=10 for x in r)/len(r):.0%}")
