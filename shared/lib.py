"""Shared loaders for the archive tests (read-only)."""
import json, glob, zipfile, io, collections, math, statistics as st, bisect, os
A='data/more/arch/'; DAY=86400; YR=365*DAY
M={m['marketId']:m for m in json.load(open(A+'markets.json'))}
def rows(fn):
    with zipfile.ZipFile(fn) as z:
        for l in io.TextIOWrapper(z.open(z.namelist()[0])):
            if l.strip(): yield json.loads(l)
FILES=collections.defaultdict(list)
for f in glob.glob(A+'market-data__*'): FILES[int(os.path.basename(f).split('__')[1].split('-')[0])].append(f)
def quotes(mid):
    o=[]
    for f in sorted(FILES[mid]):
        for r in rows(f): o.append((r['timestamp'],r['bestBid'],r['bestAsk'],r['markApr'],r['notionalOI'],r.get('latestSettlementApr')))
    o.sort(); return o
def info(mid):
    m=M[mid]; return dict(id=mid,name=m['imData']['name'],T=m['imData']['maturity'],tok=m['tokenId'],venue=m['platform']['name'],coin=m['metadata']['underlyingSymbol'],spread=m['metadata'].get('isSpreadMarket'),
        fee=int(m['config']['takerFee'])/1e18+int(m['extConfig']['settleFeeRate'])/1e18)
def fund(name):
    fn=A+'funding-rate__'+name+'.ndjson.zip'
    return [(r['timestamp'],r['annualizedFundingRate']) for r in rows(fn)] if os.path.exists(fn) else None
class Avg:
    """time-average of a stepwise series"""
    def __init__(s,x):
        s.t=[a for a,_ in x]; s.c=[0.]
        for i in range(1,len(x)): s.c.append(s.c[-1]+x[i][1]*(x[i][0]-x[i-1][0]))
    def mean(s,a,b):
        i=bisect.bisect_right(s.t,a); j=bisect.bisect_right(s.t,b)-1   # payments in (a,b]
        if j<=i or s.t[j]<b-2*DAY or s.t[i]>a+2*DAY: return None
        return (s.c[j]-s.c[max(i-1,0)])/(s.t[j]-s.t[max(i-1,0)])
def t(x):
    x=list(x)
    if len(x)<3 or st.stdev(x)==0: return float('nan')
    return st.mean(x)/(st.stdev(x)/math.sqrt(len(x)))
def q(x,p): x=sorted(x); return x[min(len(x)-1,int(p*len(x)))]
def month(ts):
    import time; return time.strftime('%Y-%m',time.gmtime(ts-DAY))
I={i:info(i) for i in M}
