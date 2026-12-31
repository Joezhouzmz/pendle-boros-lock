"""Cross-collateral arb on Boros: same rate + maturity, different collateral. Replays official order-book archive (AMM merged).
Sell fixed on market A's bids, buy fixed on B's asks, hold to maturity. Read-only."""
import json, os, zipfile, io, sys, collections, urllib.request, time, datetime as dt, bisect
B='https://historical-data.boros.finance'; O='data/more/'; C=O+'book/'; os.makedirs(C,exist_ok=True)
def get(u,data=None):
    for i in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers={'User-Agent':'research/1.0','content-type':'application/json'}),timeout=60).read()
        except OSError as e: err=e; time.sleep(3*(i+1))
    raise err
files=json.loads(get(B+'/files.json'))
fby=collections.defaultdict(list)
for f in files:
    p=f['path'].split('/')
    if p[0]=='order-book' and p[2]=='combined_0.0001': fby[int(p[1].split('-')[0])].append(f['path'])
R=json.load(open(O+'boros.json')); g=collections.defaultdict(list)
for m in R: g[m['name']].append(m)
pairs=[v for v in g.values() if len(v)==2 and v[0]['tok']!=v[1]['tok']]
px={}
for a in('BTC','ETH'):
    r=json.loads(get('https://api.hyperliquid.xyz/info',json.dumps({'type':'candleSnapshot','req':{'coin':a,'interval':'1d','startTime':1756000000000,'endTime':int(time.time()*1000)}}).encode()))
    px[a]={c['t']//86400000:float(c['c']) for c in r}
def stream(mid):
    for p in sorted(fby[mid]):
        fn=C+p.split('/')[1]+'_'+p.split('/')[-1]
        if not os.path.exists(fn):
            d=get(B+'/'+p); open(fn,'wb').write(d); time.sleep(.2)
        with zipfile.ZipFile(fn) as z:
            for l in io.TextIOWrapper(z.open(z.namelist()[0])):
                if l.strip():
                    r=json.loads(l); yield r['timestamp'],r['long'][:40],r['short'][:40]
def walk(bid,ask,qb,qa,fee,cap=1e12):
    """returns usd notional and integral of (bid-ask-fee) over it"""
    i=j=0; n=e=0.; rb=bid[0]['size']*qb if bid else 0; ra=ask[0]['size']*qa if ask else 0
    while i<len(bid) and j<len(ask) and n<cap:
        gap=bid[i]['rate']-ask[j]['rate']-fee
        if gap<=0: break
        q=min(rb,ra,cap-n); n+=q; e+=q*gap; rb-=q; ra-=q
        if rb<=1e-9: i+=1; rb=bid[i]['size']*qb if i<len(bid) else 0
        if ra<=1e-9: j+=1; ra=ask[j]['size']*qa if j<len(ask) else 0
    return n,e
def main():
    allrows=[]
    for v in sorted(pairs,key=lambda v:v[0]['mat']):
        a,b=v; coin='BTC' if 'BTC' in a['name'] else 'ETH'; T=a['mat']
        A=list(stream(a['id'])); 
        ts=[x[0] for x in A]; fee=a['tf']+b['tf']+a['sf']+b['sf']; rows=[]; steps=[]; prev=None
        for t,bl,bs in stream(b['id']):
            k=bisect.bisect_right(ts,t)-1
            if k<0 or t-ts[k]>600 or t>=T-86400: continue
            if prev: steps.append(t-prev)
            prev=t; p=px[coin].get(t//86400,None)
            if not p: continue
            qa=p if a['tok']<3 else 1; qb=p if b['tok']<3 else 1; y=(T-t)/86400/365
            al,as_=A[k][1],A[k][2]; best=None
            for d,(x,qx,yk,qy) in enumerate(((al,qa,bs,qb),(bl,qb,as_,qa))):
                if not x or not yk: continue
                n,e=walk(x,yk,qx,qy,fee); n5,e5=walk(x,yk,qx,qy,fee,5000)
                g0=x[0]['rate']-yk[0]['rate']
                if best is None or g0>best[0]: best=(g0,d,n,e*y,n5,e5*y)
            if best: rows.append((t,)+best+(y*365,))
        del A
        if not rows: print(a['name'],'no overlap'); continue
        # episodes: consecutive snapshots with profitable top of book, same direction
        ep=[]; cur=None
        for r in rows:
            if r[3]>0:
                if cur and cur[-1][2]==r[2] and r[0]-cur[-1][0]<=7200: cur.append(r)
                else: cur=[r]; ep.append(cur)
            else: cur=None
        st=sorted(steps)[len(steps)//2] if steps else 0
        print(f"{a['name']:30s} snaps {len(rows):6d} step {st:5.0f}s fee {fee*100:.2f}pp | top gap med {100*sorted(r[1] for r in rows)[len(rows)//2]:+.2f} max {100*max(r[1] for r in rows):+.2f} | profitable {sum(r[3]>0 for r in rows)/len(rows):6.2%} episodes {len(ep):3d}")
        for e in ep: allrows.append((a['name'],e))
    json.dump(allrows,open(O+'xcoll_episodes.json','w'))
if __name__=='__main__': main()
