"""v03: 実験1。ボラティリティは次の期間に続き、リターンは続かないか。"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
from data import sp500, sp500_price, us_market
from experiments import pair, persistence

rows, main = [], None
for s in (us_market(), sp500(), sp500_price()):
    e = persistence(s)
    main = main or e
    ok_v, ok_r = e["ボラ相関"] > e["ボラ範囲"][1], e["リターン範囲"][0] <= e["リターン相関"] <= e["リターン範囲"][1]
    rows.append({"市場": s.name, "期間": f"{s.r.index[0].year}〜{s.r.index[-1].year}", "期間数": e["期間数"],
                 "リターン相関": e["リターン相関"], "偶然の範囲（符号反転）": pair(e["リターン範囲"]), "開始日21通り（リターン）": pair(e["リターン開始日"]),
                 "ボラ相関": e["ボラ相関"], "偶然の範囲（並べ替え）": pair(e["ボラ範囲"]), "開始日21通り（ボラ）": pair(e["ボラ開始日"]),
                 "判定": "支持" if ok_v and ok_r else "一部不支持"})
t = pd.DataFrame(rows)
t.to_csv(c.OUT / "v03_persistence.csv", index=False)
for r in rows:
    print("\n".join(f"  {k}: {v:+.3f}" if isinstance(v, float) else f"  {k}: {v}" for k, v in r.items()), "\n")

fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4.6), gridspec_kw={"wspace": 0.28})
x = main["ret"] * 100
a.scatter(x[:-1], x[1:], s=14, color=c.C_BLUE, alpha=0.35, lw=0)
lim = np.abs(x).max() * 1.08
a.set(xlim=(-lim, lim), ylim=(-lim, lim), xlabel="ある21営業日のリターン（%）", ylabel="次の21営業日のリターン（%）")
a.set_title(f"リターン：次の期間とほぼ無関係（相関 {main['リターン相関']:+.2f}）")
v = main["vol"] * 100
b.scatter(v[:-1], v[1:], s=14, color=c.C_BLUE, alpha=0.35, lw=0)
lim = (v.min() * 0.9, v.max() * 1.1)
b.set(xscale="log", yscale="log", xlim=lim, ylim=lim, xlabel="ある21営業日のボラティリティ（年率%、対数目盛）", ylabel="次の21営業日のボラティリティ（年率%）")
for ax in (b.xaxis, b.yaxis):
    ax.set_major_locator(plt.FixedLocator([5, 10, 20, 40, 80]))
    ax.set_major_formatter(plt.FormatStrFormatter("%d"))
    ax.set_minor_formatter(plt.NullFormatter())
b.set_title(f"ボラティリティ：次の期間に続く（相関 {main['ボラ相関']:+.2f}）")
for ax in (a, b):
    ax.grid(True, which="major")
fig.text(0.01, -0.03, "米国株（市場全体）の超過リターン、1928〜2025年。データ：Kenneth R. French Data Library", color=c.C_GRAY, fontsize=8.5)
c.save(fig, "v03_persistence.png")
