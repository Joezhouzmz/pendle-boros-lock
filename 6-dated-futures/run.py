"""Dated futures vs Boros fixed + perp, same expiry (within 1 day). Annualised premium = (F/S-1)*365/days (verified).
carry: long future (pay premium b), short perp, sell Boros at bid -> bid-b. reverse: short future, long perp, buy Boros at ask -> b-ask."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('shared', '4-two-collaterals')]
from lib import *
import glob
FUT=collections.defaultdict(dict)
for fn in glob.glob(A+'futures-premium__*'):
    v,c,d=os.path.basename(fn)[len('futures-premium__'):-len('.ndjson.zip')].split('-')
    if v=='cme': continue
    r=list(rows(fn)); 
    if r: FUT[(v,c)][r[0]['expiryDate']]={x['timestamp']:x['premiumApr'] for x in r if not x['isSpotProxy']}
TK=9+7.5+4; MK=3+2.5+2; CAP=.70
tot=collections.defaultdict(list)
for i,k in I.items():
    if k['spread'] or k['coin'] not in('BTC','ETH','SOL','XRP'): continue
    for (v,c),e in FUT.items():
        if c!=k['coin']: continue
        for te,p in e.items():
            if abs(te-k['T'])>DAY: continue
            seen=set()
            for ts,b,a,mk,oi,_ in quotes(i):
                if b is None or a is None or ts not in p: continue
                h=ts//3600; T=(k['T']-ts)/YR
                if T*365<10: continue
                for sgn,g in(('carry',b-p[ts]),('reverse',p[ts]-a)):
                    e0=(g-k['fee'])*T*1e4
                    tot[(k['venue'],c,v,sgn)].append((e0-TK,e0-MK,T*365,g,k['T'],ts))
def yr(x,j): return x[j]/x[2]*3.65/CAP
print('hourly snapshots, >=10 days left; yearly % on capital')
for key,v in sorted(tot.items()):
    tk=[yr(x,0) for x in v]; mk=[yr(x,1) for x in v]
    if q(mk,.95)<2: continue
    by=collections.defaultdict(list)
    for x in v: by[month(x[4])].append(yr(x,1))
    print(key,f"n {len(v)} exp {len(by)} gap med {100*st.median([x[3] for x in v]):+.2f}pp | taker med {st.median(tk):+.1f} p95 {q(tk,.95):+.1f} max {max(tk):+.1f} >=10 {sum(x>=10 for x in tk)/len(tk):.1%} | maker med {st.median(mk):+.1f} p95 {q(mk,.95):+.1f} >=10 {sum(x>=10 for x in mk)/len(mk):.1%}", {m:round(st.median(z),1) for m,z in sorted(by.items())})
now=max(x[5] for v in tot.values() for x in v)
print('latest',now); 
for key,v in sorted(tot.items()):
    for x in v:
        if x[5]==now and x[1]>0: print(key,month(x[4]),f"days {x[2]:.0f} gap {100*x[3]:.2f}pp taker {x[0]:.1f}bp maker {x[1]:.1f}bp -> {yr(x,0):.1f}/{yr(x,1):.1f}%/yr")
