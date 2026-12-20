"""v06: 運と比べる。(1) 売り買いをコイン投げで決めた場合、(2) たくさん試したことを考えた検定。"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import OUT, PAIRS, load_market, require_data
from engine import hourly_pnl, positions, to_daily, trades_of

require_data()
FLIPS, BOOT, BLOCK = 2000, 3000, 4
rng = np.random.default_rng(14)
rows, daily = [], {}
for pair in PAIRS:
    m = load_market(pair)
    long_, short = (np.r_[0, np.cumsum(hourly_pnl(m, np.full(len(m), x), with_cost=False))] for x in (1.0, -1.0))
    for name, tf, w in positions(m):
        daily[name, tf, pair] = to_daily(m, hourly_pnl(m, w))
        b, e = trades_of(w)
        up, down = long_[e] - long_[b], short[e] - short[b]
        real = np.where(w[b] > 0, up, down).sum()
        flip = rng.random((FLIPS, len(b))) < 0.5
        luck = (flip * up + ~flip * down).sum(1)
        rows.append({"method": name, "timeframe": tf, "pair": pair, "coin_percentile": (luck < real).mean() * 100})
c = pd.DataFrame(rows)
c.to_csv(OUT / "v06_coin_flip.csv", index=False, float_format="%.2f")
print("(1) 同じ時刻に売買し、売り買いだけをコイン投げで決めた 2,000通りの中での順位（50 = 運と同じ）")
print(f"  156通りの平均 {c['coin_percentile'].mean():.1f}、中央値 {c['coin_percentile'].median():.1f}")
print("  市場ごと：" + "、".join(f"{p} {v:.0f}" for p, v in c.groupby("pair", sort=False)["coin_percentile"].mean().items()))
print(f"  上位2.5%に入った数：{(c['coin_percentile'] > 97.5).sum()}（運だけなら約4）")
print(c[c["coin_percentile"] > 97.5].to_string(index=False))


def family_test(frame: pd.DataFrame) -> tuple[str, float, float]:
    """週ごとの損益を4週ずつ引き直し、最良の t が運だけで出る確率を求める。"""
    week = (frame.index.values.astype("datetime64[D]").astype(int) + 3) // 7
    x = frame.groupby(week).sum()
    v, n = x.values, len(x)
    t = v.mean(0) / v.std(0, ddof=1) * n**0.5
    z, best = v - v.mean(0), []
    for _ in range(BOOT):
        k = ((rng.integers(0, n, n // BLOCK + 1)[:, None] + np.arange(BLOCK)) % n).ravel()[:n]
        best.append((z[k].mean(0) / z[k].std(0, ddof=1) * n**0.5).max())
    i = int(np.argmax(t))
    return " ".join(x.columns[i]) if isinstance(x.columns[i], tuple) else x.columns[i], t[i], float(np.mean(np.array(best) >= t[i]))


print("\n(2) 最良の形が、運だけでも出る確率")
d, rows = pd.DataFrame(daily).dropna(), []
pooled = d.T.groupby(level=[0, 1]).mean().T
for label, frame in [("4市場の平均（39通り）", pooled)] + [(f"{p}（39通り）", d.xs(p, axis=1, level=2)) for p in PAIRS] + [("全部（156通り）", d)]:
    name, t, p = family_test(frame)
    rows.append({"family": label, "best": name, "t": t, "p_value": p})
f = pd.DataFrame(rows)
f.to_csv(OUT / "v06_family_test.csv", index=False, float_format="%.4f")
print(f.round(2).to_string(index=False))
p = pooled.mean() * 26000
pooled_table = p.rename_axis(["method", "timeframe"]).rename("annual").reset_index()
pooled_table.to_csv(OUT / "v06_four_market_average.csv", index=False, float_format="%.4f")
print(f"\n4市場に同じ額ずつ：プラスは {(p > 0).sum()} / {len(p)}、最高 {p.max():+.2f}%（{' '.join(p.idxmax())}）")
