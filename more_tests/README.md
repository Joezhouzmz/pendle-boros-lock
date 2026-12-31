# 其他做法的测试脚本

研究时写的脚本，保留原样，注释是英文。都在仓库根目录运行：

```bash
export PYTHONPATH=more_tests; mkdir -p data/more
python3 more_tests/fetch.py && python3 more_tests/fetch_arch.py   # 先下载数据
```

| 脚本 | 测什么 |
|---|---|
| `analyze.py` | 两个交易所之间的资金费差价；现货 + 做空 + Boros 的日线版本 |
| `t1_small.py`、`t1_depth.py` | 小币种和商品 |
| `t2_susde.py` | Pendle sUSDe 对 Boros BTC/ETH |
| `t3_new.py` | 新市场刚上线时的定价偏离 |
| `t4_futures.py` | 交割合约对 Boros |
| `xcoll.py` → `xcoll_pnl.py` | 同一利率、不同抵押品 |

`analyze.py` 用日线收盘价，主回测用盘口价，所以两边的数字略有不同，以主回测为准。
