"""v04: 実験2。リターンと関係するのは、予測できた分か、予測が外れた分か。"""
from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

import common as c
from data import sp500, sp500_price, us_market
from experiments import decompose, pair

rows, main = [], None
for s in (us_market(), sp500(), sp500_price()):
    e = decompose(s)
    main = main or e
    row = {"市場": s.name, "開始": e["開始"], "期間数": e["期間数"], "予測と実際の相関": e["予測と実際の相関"]}
    for k in ("予測", "外れ"):
        row |= {k + "相関": e[k + "相関"], k + " 偶然の範囲": pair(e[k + "範囲"]), k + " 開始日21通り": pair(e[k + "開始日"]),
                k + " p（負の側）": e[k + "p負側"], k + " 通常の公式の誤判定率": e[k + "公式の誤判定"],
                k + " 検出できる相関": e[k + "検出できる相関"],
                k + " 低中高の平均リターン": " / ".join(f"{m:+.1%}" for m, _ in e[k + "3群"])}
    rows.append(row | {"判定": e["判定"]})
pd.DataFrame(rows).to_csv(c.OUT / "v04_decompose.csv", index=False)
for r in rows:
    print("\n".join(f"  {k}: {v:+.4f}" if isinstance(v, float) else f"  {k}: {v}" for k, v in r.items()), "\n")

fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, k, title, lab, xl in (
        (axes[0], "予測", "予測できた分：リターンとの関係は検出できない", ("低い", "中くらい", "高い"), "期間の前に予測したボラティリティ"),
        (axes[1], "外れ", "予測が外れた分：荒れた期間ほどリターンが低い", ("低かった", "ほぼ同じ", "高かった"), "予測と比べた実際のボラティリティ")):
    m, h = zip(*[(100 * a, 100 * b) for a, b in main[k + "3群"]])
    ax.bar(range(3), m, width=0.5, color=c.C_BLUE)
    ax.errorbar(range(3), m, yerr=h, fmt="none", ecolor=c.C_GRAY, capsize=5, lw=1.4)
    for i in range(3):
        ax.text(i, m[i] + h[i] + 0.12 if m[i] > 0 else m[i] - h[i] - 0.12, f"{m[i]:+.1f}%", ha="center", va="bottom" if m[i] > 0 else "top",
                color=c.C_INK, fontweight="bold")
    ax.axhline(0, color=c.C_GRAY, lw=1)
    ax.set_xticks(range(3), lab)
    ax.set(xlabel=xl, xlim=(-0.6, 2.6))
    ax.set_title(title)
    ax.grid(True, axis="y")
axes[0].set_ylabel("21営業日の平均超過リターン（%）")
lo, hi = axes[0].get_ylim()
axes[0].set_ylim(lo - 0.4, hi + 0.4)
fig.text(0.01, -0.06, f"米国株（市場全体）、{main['開始'].year}〜2025年の{main['期間数']}期間。縦線は95%区間。外れた分は期間が終わるまでわからないので、売買の合図には使えない。",
         color=c.C_GRAY, fontsize=8.5)
c.save(fig, "v04_decompose.png")
