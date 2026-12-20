"""v03: 4市場 × 3つの足 × 13手法で、100万円がいくらになったか。（v01の集計だけで動く）"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from common import C_BLUE, C_ORANGE, OUT, PAIRS, TF_JA, TIMEFRAMES, read_summary, save

s = read_summary()
order = list(dict.fromkeys(s["method"]))
grid = s.pivot(index="method", columns=["pair", "timeframe"], values="final").loc[order, [(p, f) for p in PAIRS for f in TIMEFRAMES]]
out = grid.copy()
out.columns = [f"{p}_{f}" for p, f in out.columns]
out.to_csv(OUT / "v03_final_value.csv", float_format="%.1f")

by = s.assign(grew=s["final"] > 100).groupby("pair")
t = by.agg(grew=("grew", "sum"), mean_annual=("annual", "mean"), median_final=("final", "median")).loc[list(PAIRS)]
t.to_csv(OUT / "v03_by_market.csv", float_format="%.4f")
print("市場ごと（39通りずつ）：資金が増えた数、年率の平均、100万円の中央値\n" + t.round(1).to_string())
n = s.assign(grew=s["final"] > 100).groupby(["method", "timeframe"])["grew"].sum()
print(f"\n4市場すべてで増えた組み合わせ：{(n == 4).sum()} / {len(n)}、3市場で増えた：{list(n[n == 3].index)}")

fig, ax = plt.subplots(figsize=(10.5, 6.6))
cmap = LinearSegmentedColormap.from_list("d", [C_ORANGE, "#f4f3ef", C_BLUE])
ax.imshow(grid.values, cmap=cmap, norm=TwoSlopeNorm(100, 20, 180), aspect="auto")
for i in range(grid.shape[0]):
    for j in range(grid.shape[1]):
        v = grid.values[i, j]
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=9.5, color="white" if v < 45 or v > 150 else "#222222")
for j in (2.5, 5.5, 8.5):
    ax.axvline(j, color="white", lw=5)
ax.set_xticks(range(12), [TF_JA[f] for _ in PAIRS for f in TIMEFRAMES], fontsize=8.5)
ax.set_yticks(range(len(order)), order)
for k, p in enumerate(PAIRS):
    ax.text(3 * k + 1, -0.85, f"{p}（増えた {int(t.loc[p, 'grew'])} / 39）", ha="center", fontsize=10)
ax.grid(False)
ax.tick_params(length=0)
for side in ax.spines.values():
    side.set_visible(False)
fig.suptitle("100万円は16年後にいくらになったか（万円、費用・スワップ込み。青＝増えた、橙＝減った）", x=0.02, ha="left", y=0.98, fontsize=12)
save(fig, "v03_markets.png")
