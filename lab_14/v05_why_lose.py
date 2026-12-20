"""v05: なぜ負けるのか。必要な勝率と実際の勝率、足の長さと費用。（図1はv01の集計だけで動く）"""
from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from common import C_BLUE, C_ORANGE, COST_BASE, COST_WIDE, OUT, TF_JA, TIMEFRAMES, has_data, read_summary, save
from engine import simulate

s = read_summary()
d = s[s["timeframe"] == "1d"].groupby("method", sort=False)[["win_rate", "breakeven_win_rate", "avg_win", "avg_loss", "annual"]].mean()
d["gap"] = d["win_rate"] - d["breakeven_win_rate"]
d.to_csv(OUT / "v05_win_rate_daily.csv", float_format="%.4f")
print("日足、4市場の平均：勝率と、損益ゼロに必要な勝率（%）\n" + d.round(1).to_string())

fig, ax = plt.subplots(figsize=(8.5, 5.4))
d = d.sort_values("win_rate")
for i, (name, r) in enumerate(d.iterrows()):
    ax.plot([r["win_rate"], r["breakeven_win_rate"]], [i, i], color="#d5d5cf", lw=3, zorder=1)
ax.scatter(d["breakeven_win_rate"], range(len(d)), s=60, color=C_ORANGE, edgecolor="white", zorder=2, label="損益ゼロに必要な勝率")
ax.scatter(d["win_rate"], range(len(d)), s=60, color=C_BLUE, edgecolor="white", zorder=3, label="実際の勝率")
ax.set_yticks(range(len(d)), d.index)
ax.set_xlabel("%（日足、4市場の平均）")
ax.legend(frameon=False, loc="lower right")
ax.set_title("勝率が高くても、必要な勝率に届かなければ負ける", loc="left")
save(fig, "v05_win_rate.png")

a = s[["annual_before_all", "annual_before_spread", "annual"]].mean()
print(f"\n156通りの平均（年率 %）：費用とスワップの前 {a.iloc[0]:+.2f}（プラスは {(s['annual_before_all'] > 0).sum()}通り）→ スワップ後 {a.iloc[1]:+.2f} → スプレッド後 {a.iloc[2]:+.2f}（プラスは {(s['annual'] > 0).sum()}通り）")
t = s.groupby("timeframe")[["trades_per_year", "annual_before_all", "annual_before_spread", "annual"]].mean().loc[list(TIMEFRAMES)]
if has_data():
    t["annual_wide_spread"] = simulate(COST_WIDE).groupby("timeframe")["annual"].mean()
    t.to_csv(OUT / "v05_cost_by_timeframe.csv", float_format="%.4f")
    t.index = [TF_JA[f] for f in t.index]
    print(f"\n足ごとの平均（年率 %）：費用とスワップの前、スワップだけ引いた後、往復 {COST_BASE} pips も引いた後、往復 {COST_WIDE} pips の場合\n" + t.round(2).to_string())
