# 备兑策略分析脚本

## 依赖环境

- Python 3.7+
- pandas, numpy, matplotlib

```bash
pip install pandas numpy matplotlib openpyxl
```

---

## 文件说明

| 脚本 | 功能 | 输出 |
|------|------|------|
| `generate_table.py` | 5只备兑策略 vs 沪深300ETF 对比表 + 净值走势图（截至 2026-02-27） | `备兑策略对比表.png`、`备兑策略净值走势.png` |
| `generate_yearly_table.py` | 备兑策略-虚值1档 逐年指标分解表（截至 2026-03-27） | `备兑策略虚值1档年度表.png` |
| `generate_yearly_table2.py` | 灵活备兑策略-普林格2号 逐年指标分解表（截至 2026-02-27） | `灵活备兑策略年度表.png` |

---

## 数据文件要求

运行前须将以下 xlsx 文件放在**与脚本相同的目录**下：

**`generate_table.py` 所需：**
- `备兑策略-虚值2档-全量.xlsx`
- `备兑策略-虚值1档-全量.xlsx`
- `备兑策略-平值-全量.xlsx`
- `备兑策略-实值1档-全量.xlsx`
- `备兑策略-实值2档-全量.xlsx`

**`generate_yearly_table.py` 所需：**
- `备兑策略-虚值1档-全量.xlsx`

**`generate_yearly_table2.py` 所需：**
- `灵活备兑策略-普林格2号-全量.xlsx`

> 如果缺少任何必需文件，脚本会打印具体缺失文件名并退出，不会静默出错。

---

## 运行方式

```bash
# 生成策略对比表与净值走势图
python generate_table.py

# 生成虚值1档逐年分解表
python generate_yearly_table.py

# 生成灵活备兑策略逐年分解表
python generate_yearly_table2.py
```

---

## 指标计算说明

- **年化收益率**：`(1 + 累计收益率)^(252/交易天数) - 1`
- **年化波动率**：日收益率标准差 × √252
- **最大回撤**：`max((净值高点 - 当日净值) / 净值高点)`
- **夏普比率**：`年化收益率 / 年化波动率`（无风险利率取 0）
- **月度胜率**：按月取末日收盘价，排除首2月和末1月后统计上涨月份占比
- **基准（沪深300ETF）收益率**：`(收盘价 + 分红) / 前日收盘价 - 1`（含分红再投资）
