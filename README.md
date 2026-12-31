# Pendle × Boros 套利研究

我们用公开历史数据测了 9 种做法，看 Pendle 和 Boros 上有没有能锁住、又明显高于美国国债（约 4%）的收益。

**结果：没有。** 全程只做回测，没有真实下单。

| | 做了什么 | 结果 |
|---|---|---|
| [1](1-three-part-lock/) | **三件套锁定**：买 HYPE 的 Pendle 存单，做空 HYPE，用 Boros 把资金费换成固定 | 年化 4.9%，算上补押金 3.8% |
| [2](2-cross-exchange/) | 两个交易所的资金费差价，用 Boros 锁定 | 年化 0.8% |
| [3](3-susde-vs-boros/) | Pendle 上 sUSDe 的利率，对 Boros 的 BTC、ETH 利率 | 平均亏 1.2 个百分点 |
| [4](4-two-collaterals/) | Boros 上同一利率、不同抵押品的两个市场，低买高卖 | $2,500 每月赚 $9–17 |
| [5](5-new-listings/) | Boros 新市场刚上线时，赌价格回归 | 每次亏约 0.14% |
| [6](6-dated-futures/) | 有到期日的期货，对 Boros | 样本较多的组合里，最好约年化 2.4% |
| [7](7-small-coins/) | 把 1、2 的做法用到小币种、黄金、原油 | 大多亏，偶尔有机会但量很小 |
| [8](8-boros-maker-rewards/) | 在 Boros 两边挂单，赚平台奖励 | 全靠奖励，奖励打五折就不赚 |
| [9](9-hype-without-lock/) | 和 1 一样，但不锁定资金费 | 近期年化 5–9%（已算补押金），但收益不固定，不算套利 |

年化都是中位数或平均数，已扣交易手续费，未扣链上费用。

![每天能锁到的年化](1-three-part-lock/charts/2-history.svg)

## 数据

- **Boros**：上线过的 268 个市场，以 BTC、ETH、HYPE 为主，来自 Hyperliquid、Binance、OKX、Lighter、Gate、KuCoin、Bybit（[分布图](1-three-part-lock/charts/3-coverage.svg)）
- **Pendle**：HYPE 类和 sUSDe 的存单
- **时间**：主要是 2025 年 9 月至 2026 年 12 月，各项目略有不同

## 运行

Python 3.10 以上，不用装库，不用 API key。都在仓库根目录运行：

```bash
python3 1-three-part-lock/fetch.py && python3 1-three-part-lock/backtest.py   # 项目 1
python3 shared/fetch_daily.py && python3 shared/fetch_archive.py              # 项目 2–8 的数据
python3 2-cross-exchange/run.py                                               # 其他项目同理
```

每个文件夹里有做法、结果和局限。*研究记录，不是投资建议。*
