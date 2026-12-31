"""Boros maker-incentive backtest, $5k quotes, hourly re-centred, official archive. Read-only.
Reward uses TODAY's budget and range for the same venue+asset (history is not published)."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('shared', '4-two-collaterals')]
import json, os, io, sys, zipfile, bisect, collections, time, urllib.request, datetime as dt, statistics as st
import xcoll as X
O=X.O; C=O+'mk/'; os.makedirs(C,exist_ok=True); Q=5000.; START=1782000000  # ~2026-06-21
API='https://api-boros.pendle.finance/apis/v1/'
PP=json.loads(X.get('https://coins.llama.fi/prices/current/coingecko:pendle'))['coins']['coingecko:pendle']['price']
ms={}; tok=None
while True:
    r=json.loads(X.get(API+'markets?limit=200'+(f'&resumeToken={tok}' if tok else ''))); ms.update({m['marketId']:m for m in r['results']}); tok=r['resumeToken']
    if not tok: break
BO={m['id']:m for m in X.R}
key=lambda n,t=None:' '.join(n.split(' ')[:-3])
now=time.time(); INC={}
for i,m in ms.items():
    if m['imData']['maturity']>now and i in BO:
        c=json.loads(X.get(API+f'incentives/maker-incentives/campaigns/{i}'))['addLiquidityIncentive']; k=key(m['imData']['name'])+' #'+str(m['tokenId'])
        for s in('long','short'):
            x=c[s]; o=INC.setdefault(k,{}).get(s)
            if x and (o is None or x['budgetPerHour']>o[0]): INC[k][s]=(x['budgetPerHour'],x['incentiveRange'],i)
        time.sleep(.2)
paths=collections.defaultdict(lambda:collections.defaultdict(list))
for f in X.files:
    p=f['path'].split('/')
    if p[0]=='market-trades': paths[int(p[1].split('-')[0])]['tr'].append(f['path'])
    if p[0]=='order-book' and p[2] in('raw','combined_0.0001'): paths[int(p[1].split('-')[0])][p[2]].append(f['path'])
def rd(ps):
    for p in sorted(ps):
        if p.split('/')[-1][:7]<'2026-06': continue
        fn=C+p.replace('/','_')
        if not os.path.exists(fn): open(fn,'wb').write(X.get(X.B+'/'+p)); time.sleep(.1)
        with zipfile.ZipFile(fn) as z:
            for l in io.TextIOWrapper(z.open(z.namelist()[0])):
                if l.strip(): yield json.loads(l)
def run(i,frac):
    m=ms[i]; b=BO[i]; k=key(m['imData']['name'])+' #'+str(m['tokenId']); inc=INC.get(k)
    if not inc: return None
    T=m['imData']['maturity']; step=m['imData']['tickStep']; coin='BTC' if 'BTC' in b['name'] else 'ETH' if 'ETH' in b['name'] else 'HYPE'
    rate=lambda t:(1 if t>=0 else -1)*(1.00005**(abs(t)*step)-1)
    raw={r['blockTimestamp']//3600:([(rate(e['t']),int(e['sz'])/1e18) for e in r['long']],[(rate(e['t']),int(e['sz'])/1e18) for e in r['short']]) for r in rd(paths[i]['raw'])}
    tr=sorted((r['blockTimestamp'],r['rate'],r['side'],r['size']) for r in rd(paths[i]['tr'])); tt=[x[0] for x in tr]
    u=dict(map(tuple,b['u'])); snaps=[]
    for r in rd(paths[i]['combined_0.0001']):
        if r['timestamp']>=START and r['long'] and r['short'] and r['timestamp']<T-3*86400: snaps.append((r['timestamp'],r['long'][0]['rate'],r['short'][0]['rate'],r['long'][:30],r['short'][:30]))
    if len(snaps)<48: return None
    res={}
    for mode in('exit','hold'):
        rew=0.; pnl=0.; fills=0; pos=0.; hrs=0; fee=b['tf']; 
        for a,z in zip(snaps,snaps[1:]):
            t,bb,ba,_,_=a; t2=z[0]
            if t2-t>7200: continue
            hrs+=(t2-t)/3600; mid=(bb+ba)/2; usd=(X.px[coin].get(t//86400) or 0) if b['tok']<3 else 1
            if not usd: continue
            y=(T-t)/31536000; y2=(T-t2)/31536000
            if pos: pnl+=pos*(((u.get(t//86400*86400,0))*(y-y2))+(z[1]+z[2])/2*y2-mid*y)-abs(pos)*b['sf']*(y-y2)
            j,j2=bisect.bisect_right(tt,t),bisect.bisect_right(tt,t2); rb=raw.get(t//3600,([],[]))
            for s,sg in(('long',1),('short',-1)):
                if s not in inc or pos*sg>=Q*.99: continue
                bud,rng,_i=inc[s]; q=mid-sg*rng*frac
                L=sum(sz for rt,sz in rb[0 if sg>0 else 1] if abs(rt-mid)<=rng)*usd
                rew+=bud*(t2-t)/3600*PP*Q/(L+Q)
                hit=sum(x[3] for x in tr[j:j2] if x[2]!=s and (q-x[1])*sg>0)*usd
                f=min(Q-pos*sg if mode=='hold' else Q,hit)
                if f>1:
                    fills+=1; m2=(z[1]+z[2])/2
                    pnl+=f*sg*(m2-q)*y2 + f*.2*fee*y2
                    if mode=='exit':
                        book=z[3] if sg>0 else z[4]; rem=f; got=0
                        for e in book:
                            c=min(rem,e['size']*usd); got+=c*e['rate']; rem-=c
                            if rem<=0: break
                        got+=rem*(book[-1]['rate']); pnl-=sg*(m2*f-got)*y2+f*fee*y2
                    else: pos+=sg*f
        if pos: pnl-=abs(pos)*(.002+fee)*(T-snaps[-1][0])/31536000
        res[mode]=(rew,pnl,fills,hrs/24)
    return k,res
def main():
    ALL=[]
    for frac in(.5,.95):
        ag=collections.defaultdict(lambda:collections.defaultdict(list))
        for i in sorted(BO):
            if ms[i]['imData']['maturity']<START+5*86400 or key(ms[i]['imData']['name'])+' #'+str(ms[i]['tokenId']) not in INC: continue
            r=run(i,frac)
            if r:
                ALL.append((frac,r[0],ms[i]['imData']['maturity'],r[1]))
                for md,v in r[1].items(): ag[r[0]][md].append((ms[i]['imData']['maturity'],)+v)
        print(f'\nquote at {frac:.0%} of incentive range; both sides, $5k each; $/30 days')
        for k,v in sorted(ag.items()):
            s=f'{k:42s} mkts {len(v["exit"]):2d} days {sum(x[4] for x in v["exit"]):4.0f}'
            for md,w in v.items():
                D=sum(x[4] for x in w)/30; nets=[(x[1]+x[2])/x[4]*30 for x in w]
                s+=f' | {md}: reward {sum(x[1] for x in w)/D:6.2f} trading {sum(x[2] for x in w)/D:7.2f} net {sum(x[1]+x[2] for x in w)/D:7.2f} fills {sum(x[3] for x in w)/D:5.1f} mkts>0 {sum(n>0 for n in nets)}/{len(nets)}'
            print(s,flush=True)
    json.dump(ALL,open(O+'maker_bt.json','w'))
if __name__=='__main__': main()
