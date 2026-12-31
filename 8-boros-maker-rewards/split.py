"""Pick markets on early maturities, score on later ones. $/30 days per market with $5k per side."""
import json, collections
A=json.load(open('data/more/maker_bt.json')); CUT=1790553600 # maturities before/after 2026-09-28
for fr in(.5,.95):
  for md in('exit','hold'):
    for hc in(1,.5):
        g=collections.defaultdict(lambda:[[0,0,0],[0,0,0]])
        for f,k,T,r in A:
            if f!=fr: continue
            rew,p,_,d=r[md]; x=g[k][T>CUT]; x[0]+=rew*hc; x[1]+=p; x[2]+=d
        n=lambda x:(x[0]+x[1])/x[2]*30 if x[2]>=20 else None
        s=sorted(((n(v[0]),n(v[1]),k,v[1][2],v[1][0]/max(v[1][2],1)*30) for k,v in g.items() if n(v[0]) is not None and n(v[1]) is not None),reverse=True)
        late=[x[1] for x in s]
        print(f"range {fr:.0%} {md} reward x{hc}: all {len(s)} markets later avg ${sum(late)/len(late):.2f}; top3 picked early ->",[(x[2],round(x[0],1),round(x[1],1)) for x in s[:3]],f"later sum ${sum(x[1] for x in s[:3]):.1f}/30d")
print('\nlater-period detail, 95% hold')
for f,k,T,r in sorted(A,key=lambda x:(x[1],x[2])):
    if f==.95 and any(k.startswith(z) for z in('Hyperliquid BTC','Lighter BTC','Gate BTC','Hyperliquid ETH','Hyperliquid HYPE','Bybit HYPE')): print(k,T//86400,{m:(round(v[0],1),round(v[1],1),v[2],round(v[3])) for m,v in r.items()})
