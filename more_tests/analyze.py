"""Locked return after costs, held to maturity. All rates annualised, in pp.
A: long spot + short perp + short Boros funding. B: short perp rich venue + long perp cheap venue + short Boros spread."""
import json, collections, statistics as st, datetime as dt, sys
R=json.load(open('data/more/boros.json')); DAY=86400
NOW=max(t for m in R for t,_,_ in m['px'])
HAIR=0.0010            # assume we sell 0.10 pp below the daily close
CAP_A=1.25; CAP_B=0.70 # capital per $1 notional (assumption: spot+perp margin / two perp legs ~3x + Boros)
def month(t): return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m')
def day(t): return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%d')
def asset(n): return next((a for a in('HYPE','BTC','ETH') if a in n),None)
def rows(m,bp,cap,lo=20,hi=100):
    u=dict(map(tuple,m['u'])); T=m['mat']; o=[]
    for t,c,v in m['px']:
        d=(T-t-DAY)/DAY                     # act the day after the close
        if not lo<=d<=hi or not v: continue
        fee=(m['tf']+m['sf']) ; perp=bp/1e4*365/d
        f=[u[k] for k in u if t<k<T]
        real=st.mean(f) if T<=NOW and len(f)>=.8*(d-1) else None
        o.append((t,d,c,100*(c-HAIR-fee-perp)/cap, None if real is None else 100*(real-perp)/cap, real))
    return o
def q(x,p): x=sorted(x); return x[min(len(x)-1,int(p*len(x)))]
def show(tag,g):
    if not g: return
    lk=[r[3] for r in g]; done=[r for r in g if r[4] is not None]
    s=f"{tag:34s} n={len(g):4d} fixed med {100*st.median([r[2] for r in g]):6.2f} | locked net/capital p25 {q(lk,.25):6.2f} med {st.median(lk):6.2f} p75 {q(lk,.75):6.2f} p95 {q(lk,.95):6.2f} | >=6%: {sum(x>=6 for x in lk)/len(lk):4.0%} >=10%: {sum(x>=10 for x in lk)/len(lk):4.0%}"
    if done: s+=f" | matured n={len(done)} locked {st.mean([r[3] for r in done]):5.2f} vs floating {st.mean([r[4] for r in done]):5.2f}"
    print(s)
for name,bps in(('A taker 23bp',23),('A maker 11bp',11)):
    print('==',name); 
    for a in('HYPE','BTC','ETH'):
        L=[(m,rows(m,bps,CAP_A)) for m in R if m['name'].startswith('Hyperliquid') and ' - ' not in m['name'] and asset(m['name'])==a]
        show(a+' all',[r for _,x in L for r in x])
        if bps==23:
            by=collections.defaultdict(list)
            for m,x in L: by[day(m['mat'])]+=x
            for k in sorted(by): show('  mat '+k,by[k])
for name,bps in(('B taker 19bp',19),('B maker 7bp',7)):
    print('==',name)
    by=collections.defaultdict(list)
    for m in R:
        if ' - ' in m['name']: by[m['name'].rsplit(' ',3)[0]]+=rows(m,bps,CAP_B)
    # two-leg version where no spread market: short HL, long X, same asset/maturity/collateral
    H={(asset(m['name']),m['mat']//DAY,m['tok']):m for m in R if m['name'].startswith('Hyperliquid') and ' - ' not in m['name']}
    for m in R:
        h=H.get((asset(m['name']),m['mat']//DAY,m['tok']))
        if not h or m is h or ' - ' in m['name'] : continue
        ph={t:(c,v) for t,c,v in h['px']}; uh=dict(map(tuple,h['u'])); ux=dict(map(tuple,m['u']))
        sm=dict(m,px=[(t,ph[t][0]-c,1 if v and ph[t][1] else 0) for t,c,v in m['px'] if t in ph],u=[(t,uh[t]-ux[t]) for t in ux if t in uh],tf=h['tf']+m['tf'],sf=h['sf']+m['sf'])
        by['2leg HL-'+m['name'].split()[0]+' '+asset(m['name'])]+=rows(sm,bps,CAP_B)
    for k in sorted(by): show(k,by[k])
    show('B ALL',[r for x in by.values() for r in x])
