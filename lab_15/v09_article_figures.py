"""v09: 記事の本文に載せる図3枚。計算は v03〜v05 と同じ関数を使い、見せ方だけをスマートフォンでも読める大きさにする。"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
from data import us_market
from experiments import decompose, persistence, sizing

plt.rcParams.update({"font.size": 13, "axes.titlesize": 15, "axes.labelsize": 13})
SRC = "データ：Kenneth R. French Data Library（米国株の市場全体、短期金利を引いた日次リターン）"
sgn = lambda v, f: f"{v:+{f}}".replace("-", "−")
minus = plt.FuncFormatter(lambda v, _: f"{v:g}".replace("-", "−"))


def note(fig, text: str, y: float) -> None:
    fig.text(0.01, y, text + "\n" + SRC, color=c.C_GRAY, fontsize=10, va="top", linespacing=1.5)


us = us_market()

# 図1：続くのは値動きの大きさだけ
e = persistence(us, n=100)  # 図に使うのは相関だけ。偶然の範囲は v03 で計算ずみ
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.2), gridspec_kw={"wspace": 0.26})
x, v = 100 * e["ret"], 100 * e["vol"]
a.scatter(x[:-1], x[1:], s=16, color=c.C_BLUE, alpha=0.35, lw=0)
lim = np.abs(x).max() * 1.08
a.set(xlim=(-lim, lim), ylim=(-lim, lim), xlabel="ある21営業日のリターン（%）", ylabel="次の21営業日（%）")
a.xaxis.set_major_formatter(minus)
a.yaxis.set_major_formatter(minus)
a.set_title(f"リターンは続かない（相関 {sgn(e['リターン相関'], '.2f')}）")
b.scatter(v[:-1], v[1:], s=16, color=c.C_BLUE, alpha=0.35, lw=0)
lim = (v.min() * 0.9, v.max() * 1.1)
b.set(xscale="log", yscale="log", xlim=lim, ylim=lim, xlabel="ある21営業日の値動きの大きさ（年率%）", ylabel="次の21営業日（年率%）")
for ax in (b.xaxis, b.yaxis):
    ax.set_major_locator(plt.FixedLocator([5, 10, 20, 40, 80]))
    ax.set_major_formatter(plt.FormatStrFormatter("%d"))
    ax.set_minor_locator(plt.NullLocator())
b.set_title(f"値動きの大きさは続く（相関 {sgn(e['ボラ相関'], '.2f')}）")
for ax in (a, b):
    ax.grid(True)
note(fig, f"1928〜2025年を21営業日ごとに区切った{e['期間数']:,}期間。右の図は対数目盛。", -0.02)
c.save(fig, "article_fig1_persistence.png")

# 図2：リターンと関係するのは、予測が外れた分
e = decompose(us, n=100)
fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, k, title, lab, xl in ((axes[0], "予測", "事前の予測では、差を検出できない", ("低い", "中くらい", "高い"), "期間の前に予測した値動きの大きさ"),
                              (axes[1], "外れ", "予測より荒れた期間は、平均でマイナス", ("予測より\n静か", "ほぼ\n予測どおり", "予測より\n荒れた"), "期間が終わってからわかること")):
    m, h = zip(*[(100 * p, 100 * q) for p, q in e[k + "3群"]])
    ax.bar(range(3), m, width=0.52, color=c.C_BLUE)
    ax.errorbar(range(3), m, yerr=h, fmt="none", ecolor=c.C_GRAY, capsize=6, lw=1.6)
    for i in range(3):
        up = m[i] > 0
        ax.text(i, m[i] + (h[i] + 0.12) * (1 if up else -1), sgn(m[i], ".1f") + "%", ha="center", va="bottom" if up else "top", color=c.C_INK, fontweight="bold", fontsize=14)
    ax.axhline(0, color=c.C_GRAY, lw=1)
    ax.set_xticks(range(3), lab)
    ax.set(xlabel=xl, xlim=(-0.6, 2.6), ylim=(-2.7, 3.2))
    ax.yaxis.set_major_formatter(minus)
    ax.set_title(title)
    ax.grid(True, axis="y")
axes[0].set_ylabel("21営業日の平均リターン（%）")
note(fig, f"{e['開始'].year}〜2025年の{e['期間数']:,}期間を、それぞれ3等分した平均。縦線は95%区間。", -0.08)
c.save(fig, "article_fig2_decompose.png")

# 図3：引き受けるリスクの量はそろう
d, z, f = sizing(us, ci=False)["path"]
z, f = 100 * z, 100 * f
fig, ax = plt.subplots(figsize=(11, 5))
ax.plot(d, f, color=c.C_ORANGE, lw=1.8, label="固定保有")
ax.plot(d, z, color=c.C_BLUE, lw=1.8, label="予測に応じて保有量を変える")
ax.set(ylabel="資産の増減の大きさ（直近1年、年率%）", ylim=(0, 46), xlim=(d[0], d[-1]))
for when, text in (("1932", "大恐慌"), ("1987", "1987年の急落"), ("2009", "金融危機"), ("2020", "コロナ")):
    s = pd.Series(f, d)[when: str(int(when) + 1)]
    ax.annotate(text, (s.idxmax(), max(s.max(), pd.Series(z, d)[s.idxmax()])), xytext=(0, 7), textcoords="offset points",
                ha="left" if when == "1932" else "center", color=c.C_GRAY, fontsize=11.5)
ax.set_title(f"固定保有は{f.min():.0f}〜{f.max():.0f}%、保有量を変えると{z.min():.0f}〜{z.max():.0f}%")
ax.grid(True, axis="y")
ax.legend(frameon=False, loc="upper center", ncols=2, labelcolor=c.C_INK)
note(fig, "固定保有は、全期間で見た資産の増減の大きさが同じになる比率にした。直近252営業日で計算。", -0.02)
c.save(fig, "article_fig3_risk.png")
