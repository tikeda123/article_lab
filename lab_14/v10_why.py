"""v10: なぜ勝てないのか。予測力と費用、手法どうしの重なり、損切りと利確の比率、当てられるもの・当てられないもの。"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import C_BLUE, C_GRAY, C_ORANGE, DAYS_PER_YEAR, OUT, PAIRS, TF_JA, TIMEFRAMES, load_market, require_data, save
from engine import hourly_pnl, positions, t_stat, to_daily, trades_of
from v09_one_combination import prepare, signal, summary, trades

require_data()
markets = {p: load_market(p) for p in PAIRS}
REVERSAL = ("RSI 30/70", "ストキャスティクス 14/3/3", "ボリンジャー逆張り 20/2σ")  # 下がったら買う手法。残りの10は上がったら買う手法


def total(x: np.ndarray) -> np.ndarray:
    return np.r_[0, np.cumsum(x)]


rows, gross_daily = [], {}
for p, m in markets.items():
    for name, tf, w in positions(m):
        begin, end = trades_of(w)
        g = hourly_pnl(m, w, with_cost=False, with_swap=False)
        before, after = total(g), total(hourly_pnl(m, w))
        gross, net = before[end] - before[begin], after[end] - after[begin]
        rows.append({"timeframe": tf, "pair": p, "method": name, "trades": len(begin), "move": gross.std() * 100, "profit": gross.mean() * 100, "cost": (gross - net).mean() * 100})
        gross_daily[p, tf, name] = to_daily(m, g)
each = pd.DataFrame(rows)
edge = each.groupby("timeframe")[["trades", "move", "profit", "cost"]].mean().loc[list(TIMEFRAMES)]
edge["needed"] = edge["cost"] / edge["move"] * 100  # 費用をまかなうのに必要な予測力（%）
edge["actual"] = edge["profit"] / edge["move"] * 100  # 実際の予測力（%）
g = pd.DataFrame(gross_daily).dropna()
edge["t_before_cost"] = [t_stat(g.xs(tf, axis=1, level=1).mean(axis=1).values) for tf in edge.index]
edge.to_csv(OUT / "v10_edge_per_trade.csv", float_format="%.4f")
print("(1) 1回の売買あたり（元本に対する %、52通りずつの平均）\n  予測力 = 費用の前の平均損益 ÷ 損益のばらつき。当てずっぽうなら 0")
print(edge.rename(index=TF_JA).rename(columns={"move": "値動きの大きさ", "profit": "費用前の利益", "cost": "費用とスワップ", "needed": "必要な予測力%", "actual": "実際の予測力%", "t_before_cost": "費用前の t"}).round(4).to_string())

rows = []
for p in PAIRS:
    for tf in TIMEFRAMES:
        d = g[p][tf]
        c = d.corr()
        eigen = np.linalg.eigvalsh(c.values)
        trend = [n for n in c if n not in REVERSAL]
        inside = c.loc[trend, trend].values[np.triu_indices(len(trend), 1)]
        rows.append({"pair": p, "timeframe": tf, "methods": len(c), "effective": eigen.sum() ** 2 / (eigen**2).sum(), "trend_corr": inside.mean(), "trend_vs_reversal": c.loc[trend, list(REVERSAL)].values.mean()})
overlap = pd.DataFrame(rows)
overlap.to_csv(OUT / "v10_overlap.csv", index=False, float_format="%.4f")
print("\n(2) 13手法の重なり（毎日の損益の相関、費用の前）。effective = 相関を考えた実質の数\n" + overlap.round(2).to_string(index=False))

rows = []
for p, m in markets.items():
    s = prepare(m)
    x = signal(s)
    for reward in (0.5, 1.0, 2.0, 3.0, 4.0):
        v = summary(m, trades(m, s, x, 2.0, reward))
        rows.append({"pair": p, "reward": reward, "trades": v["trades"], "win_rate": v["win_rate"], "random_walk": 100 / (1 + reward), "annual": v["annual"]})
ratio = pd.DataFrame(rows)
ratio.to_csv(OUT / "v10_reward_ratio.csv", index=False, float_format="%.4f")
print("\n(3) 利確の幅を変えた場合（v09 の規則、損切りは 2ATR）。random_walk = でたらめな値動きでの勝率\n" + ratio[ratio["pair"] == "USDJPY"].round(2).to_string(index=False))
print("  4市場の平均の年率 %：" + "、".join(f"{r:g}倍 {v:+.2f}" for r, v in ratio.groupby("reward")["annual"].mean().items()))

rows, points = [], {}
for p, m in markets.items():
    close = pd.Series(m.close, m.index).groupby(m.index.normalize()).last()
    r = np.log(close).diff().dropna()
    for k in (5, 20, 60):
        n = len(r) // k
        block = r.values[-n * k :].reshape(n, k)  # 重ならない k 日ずつ
        move, size = block.sum(axis=1) * 100, block.std(axis=1, ddof=1) * DAYS_PER_YEAR**0.5 * 100
        if k == 20:
            points[p] = (move, size)
        rows.append({"pair": p, "days": k, "periods": n, "direction_corr": np.corrcoef(move[:-1], move[1:])[0, 1], "size_corr": np.corrcoef(size[:-1], size[1:])[0, 1],
                     "noise_95": 1.96 / (n - 1) ** 0.5, "annual_vol": r.std() * DAYS_PER_YEAR**0.5 * 100})
power = pd.DataFrame(rows)
power["years_for_1pct"] = (2 * power["annual_vol"]) ** 2  # 年1%の優位性が t = 2 に届くまでの年数
power.to_csv(OUT / "v10_predictability.csv", index=False, float_format="%.4f")
print("\n(4) 直前の期間と次の期間の相関：方向（値上がり率）と、値動きの大きさ（ボラティリティ）\n" + power.round(3).to_string(index=False))

fig, axes = plt.subplots(1, 2, figsize=(10, 4.9))
u = power[(power["pair"] == "USDJPY") & (power["days"] == 20)].iloc[0]
move, size = points["USDJPY"]
for ax, x, color, corr, title, label in (
    (axes[0], move, C_ORANGE, u["direction_corr"], "方向は、ほとんど当てられない", "20日間の値上がり率（%）"),
    (axes[1], size, C_BLUE, u["size_corr"], "値動きの大きさは、ある程度当てられる", "20日間のボラティリティ（年率 %）"),
):
    ax.scatter(x[:-1], x[1:], s=26, color=color, alpha=0.65, edgecolor="white", lw=0.5)
    slope, level = np.polyfit(x[:-1], x[1:], 1)
    ends = np.array([x.min(), x.max()])
    ax.plot(ends, level + slope * ends, color=C_GRAY, lw=1.6)
    ax.set(xlabel=f"直前の{label}", ylabel=f"次の{label}")
    ax.set_title(f"{title}\n相関 {corr:+.2f}", loc="left", fontsize=11)
for side in ("h", "v"):
    getattr(axes[0], f"ax{side}line")(0, color="#999999", lw=0.8)
fig.suptitle("ドル円：直前の20日間と、次の20日間", x=0.01, ha="left", fontsize=12)
fig.tight_layout()
save(fig, "v10_direction_vs_size.png")
