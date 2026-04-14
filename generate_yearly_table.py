import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
matplotlib.rcParams['axes.unicode_minus'] = False

CUTOFF_DATE = '2026-03-27'

# === 1. 读取虚值1档数据 ===
FILE = '备兑策略-虚值1档-全量.xlsx'
if not os.path.exists(FILE):
    print(f'错误：数据文件缺失，请将 {FILE} 放在脚本同目录下。')
    sys.exit(1)
df = pd.read_excel(FILE)
df = df.sort_values('日期').reset_index(drop=True)
df = df[df['日期'] <= CUTOFF_DATE].reset_index(drop=True)

# 指数日收益率（含分红）
df['指数日收益率'] = 0.0
for i in range(1, len(df)):
    df.loc[i, '指数日收益率'] = (df.loc[i, '收盘价'] + df.loc[i, '分红']) / df.loc[i-1, '收盘价'] - 1
df['指数净值'] = (1 + df['指数日收益率']).cumprod()

# === 2. 逐年计算 ===
df['year'] = df['日期'].dt.year
years = sorted(df['year'].unique())

rows = []
for y in years:
    ydf = df[df['year'] == y].reset_index(drop=True)
    # 前一年最后一个净值（作为年初基准）
    mask_before = df['日期'] < ydf['日期'].iloc[0]
    prev_s = df.loc[mask_before, '策略净值'].iloc[-1] if mask_before.any() else 1.0
    prev_i = df.loc[mask_before, '指数净值'].iloc[-1] if mask_before.any() else 1.0

    s_ret = ydf['策略净值'].iloc[-1] / prev_s - 1
    i_ret = ydf['指数净值'].iloc[-1] / prev_i - 1
    s_vol = ydf['策略收益率'].std() * np.sqrt(252)
    i_vol = ydf['指数日收益率'].std() * np.sqrt(252)
    s_cummax = ydf['策略净值'].cummax()
    s_dd = -((ydf['策略净值'] - s_cummax) / s_cummax).min()
    i_cummax = ydf['指数净值'].cummax()
    i_dd = -((ydf['指数净值'] - i_cummax) / i_cummax).min()
    s_sharpe = s_ret / s_vol if s_vol > 0 else 0
    i_sharpe = i_ret / i_vol if i_vol > 0 else 0

    rows.append([str(y), s_ret, i_ret, s_ret - i_ret, s_vol, i_vol, s_dd, i_dd, s_sharpe, i_sharpe])

# 累计行
total_s = df['策略净值'].iloc[-1] / 1.0 - 1
total_i = df['指数净值'].iloc[-1] / 1.0 - 1
s_vol_all = df['策略收益率'].std() * np.sqrt(252)
i_vol_all = df['指数日收益率'].std() * np.sqrt(252)
s_dd_all = -((df['策略净值'] - df['策略净值'].cummax()) / df['策略净值'].cummax()).min()
i_dd_all = -((df['指数净值'] - df['指数净值'].cummax()) / df['指数净值'].cummax()).min()
n_years = len(df) / 252
s_ann = (1 + total_s) ** (1 / n_years) - 1
i_ann = (1 + total_i) ** (1 / n_years) - 1

rows.append(['累计', total_s, total_i, total_s - total_i, s_vol_all, i_vol_all, s_dd_all, i_dd_all, s_ann / s_vol_all, i_ann / i_vol_all])
rows.append(['年化', s_ann, i_ann, s_ann - i_ann, s_vol_all, i_vol_all, s_dd_all, i_dd_all, s_ann / s_vol_all, i_ann / i_vol_all])

# 打印验证
col_names = ['区间', 's_ret', 'i_ret', 'excess', 's_vol', 'i_vol', 's_dd', 'i_dd', 's_sharpe', 'i_sharpe']
for r in rows:
    print(f"{r[0]:>4}: s_ret={r[1]:.2%} i_ret={r[2]:.2%} excess={r[3]:.2%} s_vol={r[4]:.2%} i_vol={r[5]:.2%} s_dd={r[6]:.2%} i_dd={r[7]:.2%} s_sh={r[8]:.2%} i_sh={r[9]:.2%}")

# === 3. 绘制表格 ===
# 双表头结构
header1 = ['', '收益率', '', '', '波动率（年化）', '', '最大回撤', '', '夏普比率', '']
header2 = ['区间', '备兑策略', '沪深300ETF', '超额收益', '备兑策略', '沪深300ETF', '备兑策略虚值1档', '沪深300ETF', '备兑策略', '沪深300ETF']

table_data = []
for r in rows:
    table_data.append([
        r[0],
        f"{r[1]:.2%}", f"{r[2]:.2%}", f"{r[3]:.2%}",
        f"{r[4]:.2%}", f"{r[5]:.2%}",
        f"{r[6]:.2%}", f"{r[7]:.2%}",
        f"{r[8]:.2%}", f"{r[9]:.2%}",
    ])

all_rows = [header1, header2] + table_data
n_rows = len(all_rows)
n_cols = len(header1)

# 列宽
col_widths = [0.055, 0.08, 0.085, 0.08, 0.08, 0.085, 0.115, 0.085, 0.08, 0.085]
row_height = 0.34

fig_width = 14
fig_height = n_rows * row_height + 0.5

fig, ax = plt.subplots(figsize=(fig_width, fig_height))
ax.axis('off')
ax.set_xlim(0, sum(col_widths))
ax.set_ylim(0, n_rows * row_height)

header_color = '#C0504D'  # 深红色（参考图风格）
header_text_color = 'white'
border_color = '#C0C0C0'
alt_colors = ['#FFFFFF', '#F9F0F0']

# 绘制所有单元格
for row_i, row_data in enumerate(all_rows):
    y = (n_rows - 1 - row_i) * row_height
    x = 0
    for col_i, val in enumerate(row_data):
        w = col_widths[col_i]
        if row_i < 2:
            fc = header_color
            tc = header_text_color
            fw = 'bold'
            fs = 8.5
        else:
            data_row_i = row_i - 2
            # 累计和年化行高亮
            if data_row_i >= len(table_data) - 2:
                fc = '#FDE9D9'
            else:
                fc = alt_colors[data_row_i % 2]
            tc = '#222222'
            fw = 'bold' if col_i == 0 else 'normal'
            fs = 9

        rect = plt.Rectangle((x, y), w, row_height,
                              facecolor=fc, edgecolor=border_color, linewidth=0.6)
        ax.add_patch(rect)
        ax.text(x + w/2, y + row_height/2, str(val),
                ha='center', va='center', fontsize=fs, fontweight=fw, color=tc)
        x += w

# 覆盖绘制第一行分组标题
groups = [
    ('', 0, 1),
    ('收益率', 1, 3),
    ('波动率（年化）', 4, 2),
    ('最大回撤', 6, 2),
    ('夏普比率', 8, 2),
]

y_top = (n_rows - 1) * row_height
for title, start, span in groups:
    x = sum(col_widths[:start])
    w = sum(col_widths[start:start+span])
    rect = plt.Rectangle((x, y_top), w, row_height,
                          facecolor=header_color, edgecolor=border_color, linewidth=0.6)
    ax.add_patch(rect)
    if start == 0:
        # "区间" 跨两行
        y_merge = (n_rows - 2) * row_height
        rect2 = plt.Rectangle((x, y_merge), w, row_height * 2,
                               facecolor=header_color, edgecolor=border_color, linewidth=0.6)
        ax.add_patch(rect2)
        ax.text(x + w/2, y_merge + row_height, '区间',
                ha='center', va='center', fontsize=9, fontweight='bold', color=header_text_color)
    else:
        ax.text(x + w/2, y_top + row_height/2, title,
                ha='center', va='center', fontsize=9, fontweight='bold', color=header_text_color)

plt.tight_layout()
plt.savefig('备兑策略虚值1档年度表.png', dpi=200, bbox_inches='tight',
            facecolor='white', edgecolor='none', pad_inches=0.05)
plt.close()
print("\n=== 年度表已保存为 备兑策略虚值1档年度表.png ===")
