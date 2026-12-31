"""Draw the README charts as plain SVG (standard library only) from results/."""
import bisect, collections, csv, datetime as dt, json, os
from backtest import CAPITAL, COST_PT, OUT, PT_HAIR, QUEUE, ROOT, daily_best, load
DIR = os.path.join(ROOT, 'charts')
INK, INK2, GRID, BLUE, PALE = '#191919', '#666666', '#e6e6e6', '#257de0', '#e9eaec'
SEQ = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac']
FONT = "-apple-system,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans CJK SC','Noto Sans SC',sans-serif"

class Svg:
    def __init__(s, w, h, title, sub):
        s.w, s.h, s.b, s.title = w, h, [], title
        s.t(28, 38, title, 18, INK, 600); s.t(28, 61, sub, 13, INK2)
    def t(s, x, y, txt, size=13, fill=INK2, weight=400, anchor='start'):
        s.b.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{txt}</text>')
    def line(s, x1, y1, x2, y2, c=GRID, w=1, dash=''):
        s.b.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')
    def add(s, x): s.b.append(x)
    def save(s, name):
        os.makedirs(DIR, exist_ok=True)
        with open(os.path.join(DIR, name), 'w') as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}" role="img" font-family="{FONT}"><title>{s.title}</title>'
                    f'<rect width="{s.w}" height="{s.h}" rx="8" fill="#ffffff"/>' + '\n'.join(s.b) + '</svg>\n')

def bar(x, y, w, h, c):   # square at the baseline, rounded at the data end
    r = min(4, w / 2); return f'<path d="M{x:.1f},{y}h{w - r:.1f}a{r},{r} 0 0 1 {r},{r}v{h - 2 * r}a{r},{r} 0 0 1 -{r},{r}h-{w - r:.1f}z" fill="{c}"/>'

def waterfall(rows, bill):
    r = [x for x in rows if x['kind'] == 'pt'][-1]
    fee = {m['imData']['name']: int(m['config']['takerFee']) / 1e18 + int(m['extConfig']['settleFeeRate']) / 1e18 for m in load('boros_markets.json')}[r['market']]
    T, tied, f = float(r['days_left']), float(r['days_tied']), float(r['fixed']); a = float(r['pt_rate']) - 100 * PT_HAIR
    end = float(r['result']); s2 = end * CAPITAL; s1 = s2 * tied / T; s0 = f + a        # walk back from the result, so the steps add up exactly
    steps = [('标价合计', f'Boros 固定 {f:.1f}% + 存单 {a:.1f}%', s0), ('扣手续费', f'买卖约 {100 * COST_PT:.2f}%，只摊 {T:.0f} 天', s1),
             (f'扣排队 {QUEUE} 天', '到期后等赎回，没有利息', s2), ('摊到全部本金', f'每 $1 仓位要占用 ${CAPITAL}', end)]
    s = Svg(860, 372, f'看着 {s0:.1f}%，到手 {end:.1f}%', f'例子：{r["date"]} 入场，{r["market"].replace("Hyperliquid ", "")} 到期的市场，年化 %'); x0, k = 250, 540 / 12; top = 92
    for v in (0, 2, 4, 6, 8, 10, 12): s.line(x0 + v * k, top, x0 + v * k, top + 216); s.t(x0 + v * k, top + 236, f'{v}%', 12, INK2, anchor='middle')
    prev = None
    for i, (n, d, v) in enumerate(steps):
        y = top + 14 + i * 52
        s.t(28, y + 9, n, 14, INK, 600); s.t(28, y + 27, d, 12)
        if prev: s.add(bar(x0 + v * k + 2, y, (prev - v) * k - 2, 24, PALE))
        s.add(f'<rect x="{x0}" y="{y}" width="{v * k:.1f}" height="24" fill="{BLUE}"/>' if prev else bar(x0, y, v * k, 24, BLUE))
        s.t(x0 + (prev or v) * k + 8, y + 17, f'{v:.1f}%', 14, INK, 600); prev = v
    b = bill[-1][1]; s.line(x0 + b * k, top - 6, x0 + b * k, top + 216, INK2, 1.5, '6 4'); s.t(x0 + b * k, top - 11, f'3 个月美国国债 {b:.1f}%', 12, INK2, anchor='middle')
    s.t(28, 354, '蓝色：还剩多少。灰色：这一步扣掉的。', 12); s.save('1-waterfall.svg')

def history(rows, bill):
    s = Svg(860, 560, '15 个月里，几乎没有一天能锁到 10%', '每天条件最好的那个市场，扣完成本、按占用本金算的年化 %'); day = lambda d: dt.date.fromisoformat(d).toordinal()
    a, z = day(rows[0]['date']), day(rows[-1]['date']); x0, x1 = 64, 830; X = lambda o: x0 + (o - a) / (z - a) * (x1 - x0)
    lo, hi, H = -6, 12, 118
    for i, (c, n) in enumerate((('HYPE', 'HYPE（有合适的 Pendle 存单就用存单）'), ('BTC', 'BTC'), ('ETH', 'ETH'))):
        top = 112 + i * 148; Y = lambda v: top + (hi - max(lo, min(hi, v))) / (hi - lo) * H
        for v in (-5, 0, 5, 10): s.line(x0, Y(v), x1, Y(v), '#bdbdbd' if v == 0 else GRID); s.t(x0 - 8, Y(v) + 4, f'{v}%', 12, anchor='end')
        b = daily_best(rows, c, ('spot', 'pt')); med = sorted(float(r['result']) for r in b.values())[len(b) // 2]
        s.t(x0, top - 10, n, 14, INK, 600); s.t(x1, top - 10, f'中位数 {med:.1f}%', 13, INK, anchor='end')
        s.add('<path d="' + ' '.join(('M' if j == 0 else 'L') + f'{X(day(d)):.1f},{Y(v):.1f}' for j, (d, v) in enumerate([(d, v) for d, v in bill if a <= day(d) <= z])) + f'" fill="none" stroke="{INK2}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        p, last = '', None
        for d in sorted(b):
            o = day(d); p += f'{"M" if last is None or o - last > 3 else "L"}{X(o):.1f},{Y(float(b[d]["result"])):.1f} '; last = o
        s.add(f'<path d="{p}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    m = dt.date.fromordinal(a).replace(day=1)
    while m.toordinal() <= z:
        if m.toordinal() >= a and m.month % 3 == 1: s.t(X(m.toordinal()), 542, f'{m.year}-{m.month:02d}', 12, anchor='middle')
        m = (m + dt.timedelta(days=32)).replace(day=1)
    s.line(560, 82, 584, 82, BLUE, 2); s.t(590, 86, '能锁到的年化', 12); s.line(690, 82, 714, 82, INK2, 1.5, '6 4'); s.t(720, 86, '3 个月美国国债', 12)
    s.save('2-history.svg')

def coverage():
    c = collections.Counter(); coins = ('BTC', 'ETH', 'HYPE', '其他')
    for m in load('boros_markets.json'):
        if m['metadata'].get('isSpreadMarket'): continue
        u = m['metadata']['underlyingSymbol']; c[m['platform']['name'], u if u in coins else '其他'] += 1
    ex = sorted({e for e, _ in c}, key=lambda e: -sum(c[e, k] for k in coins)); mx = max(c.values()); s = Svg(860, 104 + 40 * len(ex) + 40, 'Boros 上线过的市场', '数字是市场个数，每个到期日、每种抵押品各算一个。项目 1 用的是 Hyperliquid 的 BTC、ETH、HYPE')
    for j, k in enumerate(coins): s.t(230 + j * 150 + 73, 94, k, 13, INK, 600, 'middle')
    for i, e in enumerate(ex):
        y = 104 + i * 40; s.t(28, y + 24, e, 14, INK)
        for j, k in enumerate(coins):
            v = c[e, k]; q = min(5, int(v / mx * 6)); s.add(f'<rect x="{230 + j * 150}" y="{y}" width="146" height="36" rx="4" fill="{SEQ[q] if v else "#f5f5f5"}"/>')
            s.t(230 + j * 150 + 73, y + 23, v or '–', 14, '#ffffff' if v and q > 2 else INK if v else INK2, 600 if v else 400, 'middle')
    s.t(28, s.h - 14, f'另有 {len(load("boros_markets.json")) - sum(c.values())} 个跨交易所价差市场，没有计入。', 12); s.save('3-coverage.svg'); return sum(c.values()), len(load('boros_markets.json'))

if __name__ == '__main__':
    rows = list(csv.DictReader(open(os.path.join(OUT, 'entries.csv'))))
    for r in rows: r['result'] = float(r['result'])
    bill = sorted(load('tbill_3m.json').items()); waterfall(rows, bill); history(rows, bill); print(coverage())
