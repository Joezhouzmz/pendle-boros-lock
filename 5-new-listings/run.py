"""New Boros markets: first days vs neighbouring maturity (same venue, coin, collateral). Trade at hour h: sell new/buy neighbour (or reverse) at bid/ask, close at bid/ask 7 days later.
P&L in bp of notional: legs scaled to equal DV (notional*time) so parallel moves cancel; floating legs cancel only while both run with equal notional -> use equal notional and count rate move * time + carry difference."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('shared', '4-two-collaterals')]
from lib import *
by=collections.defaultdict(list)
for i,k in I.items(): by[(k['venue'],k['coin'],k['tok'],bool(k['spread']))].append(i)
Q={}
def get(i):
    if i not in Q: Q[i]={r[0]:r for r in quotes(i) if r[1] is not None and r[2] is not None}
    return Q[i]
out=collections.defaultdict(list); wid=collections.defaultdict(list); one=collections.defaultdict(list)
for key,v in by.items():
    Q.clear(); v.sort(key=lambda i:(min(get(i) or {9e9:0}),i))
    for n in v[1:]:
        qn=get(n)
        if len(qn)<24*8: continue
        t0=min(qn)
        for h in(1,6,24,72):
            t1=t0+h*3600; t2=t1+7*DAY
            if t1 not in qn or t2 not in qn: continue
            wid[h].append(100*(qn[t1][2]-qn[t1][1])); wid['7d'].append(100*(qn[t2][2]-qn[t2][1])) if h==1 else None
            c=[m for m in v if m!=n and t1 in get(m) and t2 in get(m) and I[m]['T']-t2>3*DAY]
            if not c: continue
            m=min(c,key=lambda m:abs(I[m]['T']-I[n]['T'])); qm=get(m)
            if I[m]['T']==I[n]['T']: continue
            a,b=qn[t1],qm[t1]; a2,b2=qn[t2],qm[t2]
            Tn=(I[n]['T']-t1)/YR; Tm=(I[m]['T']-t1)/YR; Tn2=Tn-7/365; Tm2=Tm-7/365; w=Tn2/Tm2  # neighbour notional so rate risk matches at exit
            mid=lambda r:(r[1]+r[2])/2
            for sgn in(1,-1):
                if sgn*(mid(a)-mid(b))<=0: continue        # bet on convergence toward neighbour
                pa,pb=(a[1],b[2]) if sgn>0 else (a[2],b[1]); xa,xb=(a2[2],b2[1]) if sgn>0 else (a2[1],b2[2])
                f1=[r[5] for t,r in qn.items() if t1<t<=t2 and r[5] is not None]; f=st.mean(f1) if f1 else 0
                carry=sgn*((pa-f)-w*(pb-f))*7/365
                gross=sgn*((pa-xa)*Tn2-w*(pb-xb)*Tm2)+carry
                fee=I[n]['fee']*(Tn+Tn2)/1+w*I[m]['fee']*(Tm+Tm2)
                out[h].append((1e4*(gross-fee),1e4*gross,100*abs(mid(a)-mid(b)),I[n]['coin'],month(t0),I[n]['name'],a[4]))
for h in(1,6,24,72):
    x=out[h]
    if not x: continue
    cl=collections.defaultdict(list)
    for r in x: cl[r[4]].append(r[0])
    m=[st.mean(z) for z in cl.values()]
    print(f"hour {h:2d}: n {len(x)} clusters {len(m)} | deviation med {st.median([r[2] for r in x]):.2f}pp p95 {q([r[2] for r in x],.95):.2f} | net bp mean {st.mean([r[0] for r in x]):+.1f} med {st.median([r[0] for r in x]):+.1f} win {sum(r[0]>0 for r in x)/len(x):.0%} t(cluster) {t(m):+.2f} | gross mean {st.mean([r[1] for r in x]):+.1f} | spread med {st.median(wid[h]):.2f}pp, 7d later {st.median(wid['7d']):.2f}pp")
    big=[r for r in x if r[2]>=1.0]
    if len(big)>2: print('     deviation>=1pp: n',len(big),'net mean %.1f win %.0f%%'%(st.mean([r[0] for r in big]),100*sum(r[0]>0 for r in big)/len(big)),'OI med',round(st.median([r[6] for r in big])))
print(sorted(out[24],reverse=True)[:5]); print(sorted(out[24])[:3])
