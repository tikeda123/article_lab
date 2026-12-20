"""v04: 前半（2010〜2017年）に勝った手法は、後半（2018〜2026年）も勝ったか。（v01の集計だけで動く）"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import C_BLUE, C_GRAY, C_ORANGE, OUT, PAIRS, read_summary, save

s = read_summary()
a, b = s["annual_2010_2017"], s["annual_2018_2026"]
won, rows = a > 0, []
for label, k in (("前半プラス", won), ("前半マイナス", ~won)):
    rows.append({"group": label, "count": int(k.sum()), "second_half_positive": int((b[k] > 0).sum()),
                 "share": (b[k] > 0).mean() * 100, "first_half_annual": a[k].mean(), "second_half_annual": b[k].mean()})
top = s.nlargest(10, "annual_2010_2017")
rows.append({"group": "前半の上位10", "count": 10, "second_half_positive": int((top["annual_2018_2026"] > 0).sum()),
             "share": (top["annual_2018_2026"] > 0).mean() * 100, "first_half_annual": top["annual_2010_2017"].mean(),
             "second_half_annual": top["annual_2018_2026"].mean()})
t = pd.DataFrame(rows)
t.to_csv(OUT / "v04_persistence.csv", index=False, float_format="%.4f")
print("前半の成績で分けた、後半の成績（年率 %）\n" + t.round(1).to_string(index=False))
print(f"\n前半と後半の順位の相関：{a.corr(b, method='spearman'):.2f}（全体）")
within = s.groupby("pair").apply(lambda g: g["annual_2010_2017"].corr(g["annual_2018_2026"], method="spearman"), include_groups=False)
m = s.assign(won=won, kept=won & (b > 0)).groupby("pair")[["won", "kept"]].sum().assign(rank_corr=within).loc[list(PAIRS)]
m.to_csv(OUT / "v04_persistence_by_market.csv", float_format="%.4f")
print("市場ごと：前半プラスの数、後半もプラスの数、順位の相関\n" + m.round(2).to_string())
print("\n前半の上位10\n" + top[["method", "timeframe", "pair", "annual_2010_2017", "annual_2018_2026"]].round(1).to_string(index=False))

fig, ax = plt.subplots(figsize=(7, 6.4))
ax.scatter(a, b, s=26, color=C_GRAY, alpha=0.65, lw=0, label="156通り")
ax.scatter(top["annual_2010_2017"], top["annual_2018_2026"], s=46, color=C_ORANGE, edgecolor="white", label="前半の上位10")
ax.axhline(0, color="#333333", lw=1)
ax.axvline(0, color="#333333", lw=1)
lim = np.ceil(max(a.abs().max(), b.abs().max())) + 2
ax.set(xlim=(-lim, lim), ylim=(-lim, lim), xlabel="2010〜2017年の年率 %", ylabel="2018〜2026年の年率 %")
box = {"ha": "center", "fontsize": 10, "color": C_BLUE}
ax.text(lim * 0.55, lim * 0.9, f"両方プラス {int((won & (b > 0)).sum())}", **box)
ax.text(lim * 0.55, -lim * 0.95, f"前半だけプラス {int((won & (b <= 0)).sum())}", **box)
ax.text(-lim * 0.5, lim * 0.9, f"後半だけプラス {int((~won & (b > 0)).sum())}", **box)
ax.text(-lim * 0.5, -lim * 0.95, f"両方マイナス {int((~won & (b <= 0)).sum())}", **box)
ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.9))
ax.set_title("過去に勝った手法は、次の期間も勝ったか", loc="left")
save(fig, "v04_persistence.png")
