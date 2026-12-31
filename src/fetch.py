"""Download everything the main backtest needs (public endpoints, no key, read-only). a few minutes, ~50 MB into data/raw/.

  Boros   market list + official hourly order-book archive (Hyperliquid BTC / ETH / HYPE funding markets)
  Pendle  daily implied APY of every HYPE principal token (PT)
  US Treasury  3-month US Treasury bill rate (benchmark)
  Hyperliquid  daily candles (order-book sizes are in coins for some markets; also used for the margin check)
"""
import csv, io, json, os, time, urllib.error, urllib.request
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'raw')
ARCHIVE = 'https://historical-data.boros.finance/'
BOROS = 'https://api-boros.pendle.finance/apis/v1/'
PENDLE = 'https://api-v2.pendle.finance/core/'
HL = 'https://api.hyperliquid.xyz/info'
COINS = ('BTC', 'ETH', 'HYPE')
SINCE = 1753833600  # 2025-07-30

def get(url, body=None):
    for i in range(6):
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                         headers={'User-Agent': 'research/1.0', 'Content-Type': 'application/json'})
            return urllib.request.urlopen(req, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503): raise
            err = e
        except OSError as e: err = e
        time.sleep(5 * (i + 1))
    raise err

def save(name, obj):
    with open(os.path.join(RAW, name), 'w') as f: json.dump(obj, f)

def main():
    os.makedirs(os.path.join(RAW, 'book'), exist_ok=True)
    markets, token = [], None
    while True:
        r = json.loads(get(BOROS + 'markets?limit=200' + (f'&resumeToken={token}' if token else '')))
        markets += r['results']; token = r.get('resumeToken')
        if not token: break
    save('boros_markets.json', markets)
    ids = {m['marketId'] for m in markets if m['platform']['name'] == 'Hyperliquid'
           and m['metadata']['underlyingSymbol'] in COINS and not m['metadata'].get('isSpreadMarket')}
    n = 0
    for f in json.loads(get(ARCHIVE + 'files.json')):
        p = f['path'].split('/')
        if p[0] != 'order-book' or p[2] != 'combined_0.0001' or int(p[1].split('-')[0]) not in ids: continue
        fn = os.path.join(RAW, 'book', p[1] + '_' + p[3])
        if not os.path.exists(fn) or os.path.getsize(fn) != f['size']:   # the current month's file keeps growing
            with open(fn, 'wb') as o: o.write(get(ARCHIVE + f['path']))
            time.sleep(.2)
        n += 1
    print(len(markets), 'Boros markets,', len(ids), 'selected,', n, 'order-book files')
    pts = []
    for active in ('true', 'false'):
        for m in json.loads(get(PENDLE + f'v1/markets/all?isActive={active}'))['markets']:
            if 'HYPE' not in m['name'].upper() or m['name'] == 'dnHYPE' or 'AMM LP' in m['name'].upper(): continue
            if any(x in m['name'].upper() for x in ('USD', 'BTC', 'ETH')) or m['expiry'] < '2025-09': continue
            h = json.loads(get(PENDLE + f"v2/{m['chainId']}/markets/{m['address']}/historical-data?time_frame=day"))
            pts.append(dict(name=m['name'], expiry=m['expiry'], address=m['address'],
                            days=[(x['timestamp'], x['impliedApy'], x['tvl']) for x in h.get('results', [])]))
            time.sleep(.4)
    save('pendle_hype.json', pts); print(len(pts), 'HYPE PT markets')
    px = {}
    for c in COINS:
        r = json.loads(get(HL, {'type': 'candleSnapshot', 'req': {'coin': c, 'interval': '1d', 'startTime': SINCE * 1000, 'endTime': int(time.time() * 1000)}}))
        px[c] = {x['t'] // 86400000: (float(x['c']), float(x['h'])) for x in r}
    bill = {}   # 3-month US Treasury bill, coupon-equivalent yield
    for y in range(2025, time.gmtime().tm_year + 1):
        t = get('https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/'
                f'{y}/all?type=daily_treasury_bill_rates&field_tdr_date_value={y}&page&_format=csv').decode()
        for r in csv.DictReader(io.StringIO(t)):
            if r.get('13 WEEKS COUPON EQUIVALENT'): bill['{2}-{0}-{1}'.format(*r['Date'].split('/'))] = float(r['13 WEEKS COUPON EQUIVALENT'])
    save('tbill_3m.json', bill)
    save('prices.json', px); print({c: len(v) for c, v in px.items()}, 'daily candles')

if __name__ == '__main__': main()
