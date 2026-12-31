# 3. sUSDe 对 Boros

**做法**：sUSDe 的利息来自 BTC、ETH 的资金费，所以理论上它和 Boros 的利率应该一起变。两边价格差得多时，在 Pendle 买 sUSDe 的浮动利息（YT），在 Boros 卖出固定利率；也测了反过来做。

**怎么测**：16 个 sUSDe 市场，每天入场，持有到期，按 10 个到期月统计。下面用的是 Binance 的 BTC、ETH 利率。

**结果**
- 正着做：平均 **−1.2 个百分点**，10 个到期月里 2 个赚。
- 反着做：比直接持有 sUSDe 多 0.5 个百分点，统计上不显著。

**局限**：sUSDe 和资金费的关系在变弱，对冲比例是用全部数据算出来的，偏乐观。

**运行**：`python3 3-susde-vs-boros/run.py`，输出见 [results.txt](results.txt)。
