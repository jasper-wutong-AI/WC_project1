import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
matplotlib.rcParams['axes.unicode_minus'] = False

CUTOFF_DATE = '2026-02-27'

# === 1. 读取5个策略文件 ===
files = {
    '近月虚2档': '备兑策略-虚值2档-全量.xlsx',
    '近月虚1档': '备兑策略-虚值1档-全量.xlsx',
    '近月平值':  '备兑策略-平值-全量.xlsx',
    '近月实1档': '备兑策略-实值1档-全量.xlsx',
    '近月实2档': '备兑策略-实值2档-全量.xlsx',
}

# 检查所有数据文件是否存在
missing = [f for f in files.values() if not os.path.exists(f)]
if missing:
    print('错误：以下数据文件缺失，请将 xlsx 文件放在脚本同目录下：')
    for m in missing:
        print(f'  - {m}')
    sys.exit(1)

strategies = {}
for name, f in files.items():
    df = pd.read_excel(f)
    df = df.sort_values('日期').reset_index(drop=True)
    df = df[df['日期'] <= CUTOFF_DATE].reset_index(drop=True)
    # 指数日收益率（含分红：total return = (P_t + D_t) / P_{t-1} - 1）
    df['指数日收益率'] = 0.0
    for i in range(1, len(df)):
        df.loc[i, '指数日收益率'] = (df.loc[i, '收盘价'] + df.loc[i, '分红']) / df.loc[i-1, '收盘价'] - 1
    # 指数净值（含分红再投资）
    df['指数净值'] = (1 + df['指数日收益率']).cumprod()
    strategies[name] = df

# === 2. 指标函数 ===
def calc_annualized_return(nav_series):
    """年化收益率（用交易日/252）"""
    total_return = nav_series.iloc[-1] / nav_series.iloc[0] - 1
    n_years = len(nav_series) / 252
    return (1 + total_return) ** (1 / n_years) - 1

def calc_annualized_vol(daily_returns):
    """年化波动率"""
    return daily_returns.std() * np.sqrt(252)

def calc_max_drawdown(nav_series):
    """最大回撤"""
    cummax = nav_series.cummax()
    drawdown = (nav_series - cummax) / cummax
    return -drawdown.min()

def calc_sharpe_ratio(ann_return, ann_vol):
    """夏普比率 = 年化收益率 / 年化波动率"""
    if ann_vol == 0:
        return 0
    return ann_return / ann_vol

def calc_monthly_winrate(df, col, date_col='日期'):
    """月度胜率：跳过前2个月收益和最后1个月收益（不完整月）"""
    df_copy = df[[date_col, col]].copy()
    df_copy[date_col] = pd.to_datetime(df_copy[date_col])
    df_copy = df_copy.set_index(date_col)
    monthly = df_copy.resample('M').last()
    monthly['月收益'] = monthly[col].pct_change()
    monthly = monthly.dropna()
    # 跳过前2个和最后1个（不完整月份）
    monthly = monthly.iloc[2:-1]
    win_rate = (monthly['月收益'] > 0).sum() / len(monthly)
    return win_rate

# === 3. 汇总 ===
results = []
for name, df in strategies.items():
    strat_nav = df['策略净值']
    strat_ret = df['策略收益率']
    idx_nav = df['指数净值']
    idx_ret = df['指数日收益率']

    s_ann = calc_annualized_return(strat_nav)
    i_ann = calc_annualized_return(idx_nav)
    s_vol = calc_annualized_vol(strat_ret)
    i_vol = calc_annualized_vol(idx_ret)

    results.append({
        '期权档位': name,
        '备兑_收益率': s_ann,
        'ETF_收益率': i_ann,
        '超额收益': s_ann - i_ann,
        '备兑_波动率': s_vol,
        'ETF_波动率': i_vol,
        '备兑_回撤': calc_max_drawdown(strat_nav),
        'ETF_回撤': calc_max_drawdown(idx_nav),
        '备兑_夏普': calc_sharpe_ratio(s_ann, s_vol),
        'ETF_夏普': calc_sharpe_ratio(i_ann, i_vol),
        '备兑_月胜': calc_monthly_winrate(df, '策略净值'),
        'ETF_月胜': calc_monthly_winrate(df, '收盘价'),
    })

res_df = pd.DataFrame(results)
order = ['近月虚2档', '近月虚1档', '近月平值', '近月实1档', '近月实2档']
res_df['期权档位'] = pd.Categorical(res_df['期权档位'], categories=order, ordered=True)
res_df = res_df.sort_values('期权档位').reset_index(drop=True)

# 打印检查
for _, r in res_df.iterrows():
    print(f"\n{r['期权档位']}:")
    print(f"  策略收益率: {r['备兑_收益率']:.2%}  ETF: {r['ETF_收益率']:.2%}  超额: {r['超额收益']:.2%}")
    print(f"  策略波动率: {r['备兑_波动率']:.2%}  ETF: {r['ETF_波动率']:.2%}")
    print(f"  策略回撤:   {r['备兑_回撤']:.2%}  ETF: {r['ETF_回撤']:.2%}")
    print(f"  策略夏普:   {r['备兑_夏普']:.4f}  ETF: {r['ETF_夏普']:.4f}")
    print(f"  策略月胜率: {r['备兑_月胜']:.2%}  ETF: {r['ETF_月胜']:.2%}")

# === 4. 绘制表格图片（双表头） ===

# 表格数据：第一行是分组标题，第二行是子标题，之后是数据
header1 = ['期权档\n位', '收益率', '', '', '波动率（年化）', '', '最大回撤', '', '夏普比率', '', '月度胜率', '']
header2 = ['', '备兑策略', '沪深\n300ETF', '超额收益', '备兑策略', '沪深\n300ETF', '备兑策略', '沪深\n300ETF', '备兑策略', '沪深\n300ETF', '备兑策略', '沪深300ETF']

data_rows = []
for _, r in res_df.iterrows():
    data_rows.append([
        r['期权档位'],
        f"{r['备兑_收益率']:.2%}",
        f"{r['ETF_收益率']:.2%}",
        f"{r['超额收益']:.2%}",
        f"{r['备兑_波动率']:.2%}",
        f"{r['ETF_波动率']:.2%}",
        f"{r['备兑_回撤']:.2%}",
        f"{r['ETF_回撤']:.2%}",
        f"{r['备兑_夏普']:.2%}",
        f"{r['ETF_夏普']:.2%}",
        f"{r['备兑_月胜']:.2%}",
        f"{r['ETF_月胜']:.2%}",
    ])

all_rows = [header1, header2] + data_rows
n_rows = len(all_rows)
n_cols = len(header1)

# 列宽（手动调节）
col_widths = [0.08] + [0.084]*11  # 12 columns

fig_width = 15
row_height = 0.38
fig_height = n_rows * row_height + 0.5

fig, ax = plt.subplots(figsize=(fig_width, fig_height))
ax.axis('off')
ax.set_xlim(0, sum(col_widths))
ax.set_ylim(0, n_rows * row_height)

header_color = '#1B2A4A'
header_text = 'white'
border_color = '#C0C0C0'
alt_colors = ['#FFFFFF', '#F2F2F2']

# 绘制单元格
for row_i, row_data in enumerate(all_rows):
    y = (n_rows - 1 - row_i) * row_height
    x = 0
    for col_i, val in enumerate(row_data):
        w = col_widths[col_i]
        # 背景色
        if row_i < 2:
            fc = header_color
            tc = header_text
            fw = 'bold'
            fs = 9
        else:
            fc = alt_colors[(row_i - 2) % 2]
            tc = '#222222'
            fw = 'bold' if col_i == 0 else 'normal'
            fs = 9.5

        rect = plt.Rectangle((x, y), w, row_height, 
                              facecolor=fc, edgecolor=border_color, linewidth=0.6)
        ax.add_patch(rect)
        ax.text(x + w/2, y + row_height/2, str(val),
                ha='center', va='center', fontsize=fs, fontweight=fw, color=tc)
        x += w

# 合并第一行的分组标题区域（画覆盖矩形）
# 分组定义：(标题, 起始列, 跨列数)
groups = [
    ('期权档\n位', 0, 1),
    ('收益率', 1, 3),
    ('波动率（年化）', 4, 2),
    ('最大回撤', 6, 2),
    ('夏普比率', 8, 2),
    ('月度胜率', 10, 2),
]

y_top = (n_rows - 1) * row_height
for title, start, span in groups:
    x = sum(col_widths[:start])
    w = sum(col_widths[start:start+span])
    # 覆盖原本分开的单元格
    rect = plt.Rectangle((x, y_top), w, row_height,
                          facecolor=header_color, edgecolor=border_color, linewidth=0.6)
    ax.add_patch(rect)
    # "期权档位" 跨两行
    if start == 0:
        y_merge = (n_rows - 2) * row_height
        rect2 = plt.Rectangle((x, y_merge), w, row_height * 2,
                               facecolor=header_color, edgecolor=border_color, linewidth=0.6)
        ax.add_patch(rect2)
        ax.text(x + w/2, y_merge + row_height, title,
                ha='center', va='center', fontsize=9, fontweight='bold', color=header_text)
    else:
        ax.text(x + w/2, y_top + row_height/2, title,
                ha='center', va='center', fontsize=9, fontweight='bold', color=header_text)

plt.tight_layout()
plt.savefig('备兑策略对比表.png', dpi=200, bbox_inches='tight',
            facecolor='white', edgecolor='none', pad_inches=0.05)
plt.close()
print("\n\n=== 表格已保存为 备兑策略对比表.png ===")


# === 5. 净值折线图 ===
# 颜色与图例顺序匹配参考图
line_cfg = {
    '沪深300ETF':  {'col': '指数净值',  'key': '近月平值',  'color': '#4472C4', 'lw': 1.5, 'zorder': 3},
    '虚值1档策略': {'col': '策略净值',  'key': '近月虚1档', 'color': '#FF4B4B', 'lw': 1.2, 'zorder': 4},
    '实值1档策略': {'col': '策略净值',  'key': '近月实1档', 'color': '#A0A0A0', 'lw': 1.2, 'zorder': 4},
    '虚值2档策略': {'col': '策略净值',  'key': '近月虚2档', 'color': '#FFC000', 'lw': 1.2, 'zorder': 4},
    '实值2档策略': {'col': '策略净值',  'key': '近月实2档', 'color': '#1F3864', 'lw': 1.5, 'zorder': 5},
    '平值策略':    {'col': '策略净值',  'key': '近月平值',  'color': '#70AD47', 'lw': 1.2, 'zorder': 4},
}

fig2, ax2 = plt.subplots(figsize=(12, 6))

for label, cfg in line_cfg.items():
    df_plot = strategies[cfg['key']]
    ax2.plot(df_plot['日期'], df_plot[cfg['col']],
             label=label, color=cfg['color'],
             linewidth=cfg['lw'], zorder=cfg['zorder'])

# X轴：每年12月的第一个交易日显示"YYYY年12月"
import matplotlib.dates as mdates
from matplotlib.ticker import FixedLocator, FixedFormatter

# 找每年12月的第一个交易日作为刻度
ref_df = strategies['近月平值']
tick_dates = []
tick_labels = []
for year in range(2019, 2027):
    dec_dates = ref_df[ref_df['日期'].dt.month == 12]['日期']
    dec_dates = dec_dates[dec_dates.dt.year == year]
    if len(dec_dates) > 0:
        tick_dates.append(dec_dates.iloc[0])
        tick_labels.append(f'{year}年12月')

ax2.set_xticks(tick_dates)
ax2.set_xticklabels(tick_labels, fontsize=9)

# Y轴
ax2.set_ylim(0.80, 1.60)
ax2.yaxis.set_major_locator(plt.MultipleLocator(0.10))
ax2.yaxis.set_minor_locator(plt.MultipleLocator(0.05))
ax2.tick_params(axis='y', labelsize=9)

# 网格
ax2.grid(axis='y', color='#E0E0E0', linewidth=0.6, zorder=1)
ax2.set_axisbelow(True)

# 图例在底部
ax2.legend(loc='upper center', bbox_to_anchor=(0.5, -0.10),
           ncol=6, fontsize=9, frameon=False,
           handlelength=2.0, columnspacing=1.2)

# 边框只保留左和下
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)
ax2.spines['left'].set_color('#CCCCCC')
ax2.spines['bottom'].set_color('#CCCCCC')

plt.tight_layout()
plt.savefig('备兑策略净值走势.png', dpi=200, bbox_inches='tight',
            facecolor='white', edgecolor='none', pad_inches=0.1)
plt.close()
print("=== 折线图已保存为 备兑策略净值走势.png ===")
