"""Order-book depth for the small-coin cross-venue episodes that looked good (hourly archive)."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('shared', '4-two-collaterals')]
from lib import *
import urllib.request, bisect
from xcoll import walk, get, B, fby, C
I={i:info(i) for i in M}
def stream(mid):
    for p in sorted(fby[mid]):
        fn=C+p.split('/')[1]+'_'+p.split('/')[-1]
        if not os.path.exists(fn): open(fn,'wb').write(get(B+'/'+p))
        for r in rows(fn): yield r['timestamp'],r['long'][:40],r['short'][:40]
for hi,lo in((105,106),(103,104),(65,64),(93,94),(106,105),(131,133),(132,134)):
    a,b=I[hi],I[lo]
    if a['T']//DAY!=b['T']//DAY: print('mat differs',a['name'],b['name']); continue
    X=list(stream(hi)); ts=[x[0] for x in X]; fee=a['fee']+b['fee']; day={}
    for t0,bl,bs in stream(lo):
        k=bisect.bisect_right(ts,t0)-1
        if k<0 or t0-ts[k]>1800: continue
        T=(a['T']-t0)/YR
        if T*365<5: continue
        n,e=walk(X[k][1],bs,1,1,fee+.0019/T); 
        if n>0 and (t0//DAY not in day or e*T>day[t0//DAY][1]): day[t0//DAY]=(n,e*T,T*365)
    print(a['name'],'sell /',b['name'],'buy: profitable days',len(day),'| best-hour notional med',round(st.median([v[0] for v in day.values()])) if day else 0,'profit $ med',round(st.median([v[1] for v in day.values()]),1) if day else 0,'max',round(max([v[1] for v in day.values()]),1) if day else 0)
