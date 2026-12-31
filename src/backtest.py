"""How much could be locked in, every day, for real money?

Position (per $1 of notional): buy the coin (HYPE: a Pendle PT when one matures close to the Boros market), short the same
amount of the Hyperliquid perp, and on Boros pay away the floating funding for a fixed rate. Held to maturity the result
does not depend on the price or on funding. One entry per day and market, at the first hourly snapshot of the day (UTC).

  fixed rate  = average price of selling SIZE dollars into the real order book (hourly archive), not the mid
  PT rate     = previous day's implied APY minus PT_HAIR (daily figure, not a quote: see README, limits)
  result      = (fixed + PT - Boros fees) x time - trading costs, divided by capital, annualised over the days money is tied up
"""
import bisect, collections, csv, datetime as dt, glob, io, json, os, statistics as st, zipfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); RAW = os.path.join(ROOT, 'data', 'raw'); OUT = os.path.join(ROOT, 'results')
DAY = 86400
SIZE = 2500.          # dollars of funding sold per entry
CAPITAL = 1.25        # dollars tied up per $1 notional: $1 of coin + $0.25 margin (perp + Boros)
COST_SPOT = .0023     # Hyperliquid taker: spot 7 bp x2 + perp 4.5 bp x2
COST_PT = .0027       # same with a PT instead of spot (from a $10k quote on 2026-12-29)
PT_HAIR = .0010       # PT bought 0.10 pp below the daily implied APY
QUEUE = 7             # days to redeem staked HYPE after the PT matures
TOPUP = .15           # the short needs extra margin once the coin has risen this much; the extra cash then counts as capital
MIN_D, MAX_D = 14, 100
PT_NAMES = ('stHYPE', 'kHYPE'); PT_GAP = 10   # PT and Boros maturities at most this many days apart

ts = lambda s: int(dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp())
ymd = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime('%Y-%m-%d')
def load(n): return json.load(open(os.path.join(RAW, n)))
def q(x, p): x = sorted(x); return x[min(len(x) - 1, int(p * len(x)))]

def sell(levels, unit, size=None):
    """average fixed rate received for `size` dollars; None if the book is too thin"""
    left = size = size or SIZE; got = 0.
    for l in levels:
        x = min(left, l['size'] * unit); got += x * l['rate']; left -= x
        if left <= 1e-6: return got / size
    return None

def snapshots(mid):
    """first order-book snapshot of each UTC day"""
    seen = {}
    for f in sorted(glob.glob(os.path.join(RAW, 'book', f'{mid}-*'))):
        with zipfile.ZipFile(f) as z:
            for line in io.TextIOWrapper(z.open(z.namelist()[0])):
                if not line.strip(): continue
                r = json.loads(line); d = r['timestamp'] // DAY
                if d not in seen or r['timestamp'] < seen[d]['timestamp']: seen[d] = r
    return seen

def result(fixed, fee, T, pt=None, Tpt=0):
    """annualised % on capital; T = days to Boros maturity, Tpt = days to PT maturity"""
    if pt is None: inc, days = (fixed - fee) * T / 365 - COST_SPOT, T
    else: inc, days = (fixed - fee) * T / 365 + (1 + pt) ** (Tpt / 365) - 1 - COST_PT, max(T, Tpt + QUEUE)
    return 100 * inc / CAPITAL * 365 / days, days

def build(names=PT_NAMES, size=None):
    px = load('prices.json'); pts = [p for p in load('pendle_hype.json') if p['name'] in names]
    for p in pts: p['T'] = ts(p['expiry']); p['d'] = {ts(t) // DAY: a for t, a, v in p['days'] if a is not None and v and v > 3e5}
    rows, thin = [], collections.Counter()
    for m in load('boros_markets.json'):
        coin = m['metadata']['underlyingSymbol']
        if m['platform']['name'] != 'Hyperliquid' or coin not in px or m['metadata'].get('isSpreadMarket'): continue
        T = m['imData']['maturity']; fee = int(m['config']['takerFee']) / 1e18 + int(m['extConfig']['settleFeeRate']) / 1e18
        for d, r in snapshots(m['marketId']).items():
            left = (T - r['timestamp']) / DAY; p0 = px[coin].get(str(d - 1))
            if not MIN_D <= left <= MAX_D or not p0: continue
            f = sell(r['long'], 1 if m['tokenId'] == 3 else p0[0], size)     # token 3 = USDT-margined, sizes already in dollars
            if f is None: thin[coin] += 1; continue
            base = dict(date=ymd(d * DAY), coin=coin, market=m['imData']['name'], boros_maturity=ymd(T), days_left=round(left, 1), fixed=round(100 * f, 3))
            def add(kind, res, days, pt='', name=''):
                hi = [px[coin][str(k)][1] for k in range(d, min(d + int(days) + 1, max(map(int, px[coin])) + 1)) if str(k) in px[coin]]
                rows.append(dict(base, kind=kind, pt=name, pt_rate=pt, days_tied=round(days, 1), result=round(res, 3), max_price_rise=round(100 * (max(hi) / p0[0] - 1), 1),
                                 result_topup=round(res * CAPITAL / (CAPITAL + max(0, max(hi) / p0[0] - 1 - TOPUP)), 3)))
            add('spot', *result(f, fee, left))
            best = None
            for p in pts if coin == 'HYPE' else ():
                a = p['d'].get(d - 1); Tpt = (p['T'] - r['timestamp']) / DAY
                if a is None or abs(p['T'] - T) > PT_GAP * DAY or Tpt < 7: continue
                x = result(f, fee, left, a - PT_HAIR, Tpt)
                if best is None or x[0] > best[0][0]: best = (x, a, p['name'])
            if best: add('pt', *best[0], round(100 * best[1], 3), best[2])
    return rows, thin

def daily_best(rows, coin, kinds):
    o = {}
    for r in rows:
        if r['coin'] == coin and r['kind'] in kinds and (r['date'] not in o or r['result'] > o[r['date']]['result']): o[r['date']] = r
    return o

def stats(rs):
    x = [r['result'] for r in rs]
    return dict(entries=len(x), days=len({r['date'] for r in rs}), maturities=len({r['boros_maturity'] for r in rs}), p10=round(q(x, .1), 2), median=round(st.median(x), 2), median_topup=round(st.median(r['result_topup'] for r in rs), 2), p90=round(q(x, .9), 2),
                best=round(max(x), 2), share_ge_10=round(sum(v >= 10 for v in x) / len(x), 3), share_negative=round(sum(v < 0 for v in x) / len(x), 3),
                share_price_up_15=round(sum(r['max_price_rise'] > 15 for r in rs) / len(rs), 3))

def main():
    os.makedirs(OUT, exist_ok=True); rows, thin = build(); rows.sort(key=lambda r: (r['date'], r['coin'], r['market'], r['kind']))
    with open(os.path.join(OUT, 'entries.csv'), 'w', newline='') as f: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    bill = sorted(load('tbill_3m.json').items())
    S = dict(first=rows[0]['date'], last=rows[-1]['date'], too_thin=dict(thin), tbill_last=bill[-1], groups={})
    for k, c, kind in (('HYPE + Pendle PT', 'HYPE', 'pt'), ('HYPE spot', 'HYPE', 'spot'), ('BTC spot', 'BTC', 'spot'), ('ETH spot', 'ETH', 'spot')):
        S['groups'][k] = stats([r for r in rows if r['coin'] == c and r['kind'] == kind])
    pt = [r for r in rows if r['kind'] == 'pt']; key = {(r['date'], r['market']): r for r in rows if r['kind'] == 'spot'}
    S['pt_vs_spot_same_entries'] = round(st.median(r['result'] - key[r['date'], r['market']]['result'] for r in pt), 2)
    S['pt_by_maturity'] = {k: stats([r for r in pt if r['boros_maturity'] == k]) for k in sorted({r['boros_maturity'] for r in pt})}
    bd = dict(bill); ks = sorted(bd)
    for c in ('HYPE', 'BTC', 'ETH'):
        b = daily_best(rows, c, ('spot', 'pt')); x = [r['result'] for r in b.values()]
        ex = [r['result'] - bd[ks[max(0, bisect.bisect_right(ks, d) - 1)]] for d, r in b.items()]
        S.setdefault('best_market_each_day', {})[c] = dict(days=len(x), median=round(st.median(x), 2), share_ge_10=round(sum(v >= 10 for v in x) / len(x), 3), share_above_tbill=round(sum(v > 0 for v in ex) / len(ex), 3))
    with open(os.path.join(OUT, 'summary.json'), 'w') as f: json.dump(S, f, indent=1, ensure_ascii=False)
    print(json.dumps(S, indent=1))

if __name__ == '__main__': main()
