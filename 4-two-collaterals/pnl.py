"""P&L of cross-collateral episodes. One trade per episode, held to maturity."""
import json, statistics as st, datetime as dt, collections, urllib.request, time
O='data/more/'
E=json.load(open(O+'xcoll_episodes.json')); R=json.load(open(O+'boros.json'))
info=collections.defaultdict(list)
for m in R: info[m['name']].append(m)
def cand(a):
    req=urllib.request.Request('https://api.hyperliquid.xyz/info',json.dumps({'type':'candleSnapshot','req':{'coin':a,'interval':'1d','startTime':1756000000000,'endTime':int(time.time()*1000)}}).encode(),{'content-type':'application/json'})
    return {c['t']//86400000:float(c['c']) for c in json.load(urllib.request.urlopen(req,timeout=30))}
PX={a:cand(a) for a in('BTC','ETH')}
H=[[len(ep) for _,ep in E]]
q=lambda x,p: sorted(x)[min(len(x)-1,int(p*len(x)))]
print('episodes',len(E),'last >=2 snapshots',sum(len(e)>1 for _,e in E),'median hours',st.median([len(e) for _,e in E]))
for lab,ix in(('first snapshot',0),('second snapshot (gap lasted >=1h)',1)):
    s=[(n,e[ix]) for n,e in E if len(e)>ix]
    full=[r[4] for _,r in s]; N=[r[3] for _,r in s]; f5=[r[6] for _,r in s]
    print(f"\n[{lab}] trades {len(s)}\n  no capital limit: notional med ${st.median(N):,.0f} p90 ${q(N,.9):,.0f}; profit/trade med ${st.median(full):.2f} p90 ${q(full,.9):.2f} max ${max(full):.0f}; total ${sum(full):,.0f}")
    print(f"  max $5k notional: profit/trade med ${st.median(f5):.2f} p90 ${q(f5,.9):.2f} max ${max(f5):.2f}; total ${sum(f5):,.0f}")
    by=collections.Counter()
    for _,r in s: by[dt.datetime.fromtimestamp(r[0],dt.timezone.utc).strftime('%Y-%m')]+=r[4]
    print('  full-size $ by month',{k:round(v) for k,v in sorted(by.items())})
    for thr in(2,4):
      for cap in(250,2500):
        openp=[]; tot=gross=0; k=0; res=[]; entered=set(); bym=collections.Counter()
        for n,r in sorted(s,key=lambda x:x[1][0]):
            t,g,d,NN,e,n5,e5,days=r; openp=[(x,c) for x,c in openp if x>t]
            mult=1 if cap==250 else 4      # 4 lots of 5k approximated by scaling, capped by full-book profit
            ntl=min(n5*mult,NN); pr=min(e5*mult,e)
            c=2*2*.645*.08*max(days,10)/365*ntl   # two legs, 2x initial margin
            fee=0 if n in entered else 2.0
            if pr-fee<thr or sum(x for _,x in openp)+c>cap: continue
            ms=info[n]; T=ms[0]['mat']; coin='BTC' if 'BTC' in n else 'ETH'; m=next(x for x in ms if x['tok']<3); ai=ms.index(m)
            p0=PX[coin].get(t//86400); p1=PX[coin].get(min(T//86400,max(PX[coin])))
            fl=[u for tt,u in m['u'] if t<tt<T]; cl=[c_ for tt,c_,v in m['px'] if tt<=t]
            # d==0: sold fixed on first market in list -> coin leg pays floating if it is that market
            rr=None
            if fl and cl and len(fl)>=.8*(days-1) and T<time.time():
                sgn=-1 if (ai==0)==(d==0) else 1
                rr=sgn*ntl*days/365*(st.mean(fl)-cl[-1])*(p1/p0-1); res.append(rr)
            entered.add(n); openp.append((T,c)); k+=1; tot+=pr-fee; bym[dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m')]+=pr-fee
        print(f"  cap ${cap} min profit ${thr}: trades {k}, total ${tot:.0f} over ~15 months (${tot/15:.1f}/month, {tot/cap/1.25*100:.0f}%/yr on capital) | size-drift residual sd ${st.pstdev(res) if len(res)>1 else 0:.2f} worst ${min(res) if res else 0:.2f} (n={len(res)})")
top=sorted(E,key=lambda x:-max(r[4] for r in x[1]))[:8]; print('\nlargest episodes')
for n,e in top:
    r=max(e,key=lambda r:r[4]); print(' ',n,dt.datetime.fromtimestamp(r[0],dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),f"gap {100*r[1]:.2f}pp notional ${r[3]:,.0f} profit ${r[4]:.0f} lasted {len(e)}h days left {r[7]:.0f}")
