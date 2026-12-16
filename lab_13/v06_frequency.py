"""検証6: 「1分足にしてもドリフトの情報は増えない」。

記事の実験: 1年分の1分足98,280本を5分足・30分足・日足にまとめ直して年率ドリフトを推定 → 500通りで一致。
ここでは同じ実験に加えて、理解のために次を比べる。
- ボラティリティ σ の推定は、刻みを細かくするほど正確になる（実現ボラティリティ）
- 価格に直線を当てはめる（OLSでトレンド線を引く）推定は、全データを使うのに始点・終点の差より悪い
  （ブラウン運動の回帰の傾きの分散は 6σ²/(5T)。標準誤差で約1.095倍）

ドリフト推定が刻み方によらないのは、ブラウン運動では μ についての十分統計量が「終値−始値」
だけだから（途中の経路は μ の情報を持たない）。
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_ORANGE, DAYS, MIN_PER_YEAR, MU, SIGMA, check, plt, save

PATHS = 500
dt = 1 / MIN_PER_YEAR
rng = np.random.default_rng(99)
freqs = {"1分足": 1, "5分足": 5, "30分足": 30, "日足": 390, "月足": 390 * 21}

mu_hat = {k: np.empty(PATHS) for k in freqs}
sig_hat = {k: np.empty(PATHS) for k in freqs}
ols_hat = np.empty(PATHS)
max_diff = 0.0
t_day = np.arange(1, DAYS + 1) / DAYS
for p in range(PATHS):
    r = MU * dt + SIGMA * np.sqrt(dt) * rng.standard_normal(MIN_PER_YEAR)
    vals = []
    for k, m in freqs.items():
        s = r.reshape(-1, m).sum(axis=1)  # m本ずつまとめ直す
        n = s.size
        h = m * dt  # 1本の長さ（年）
        mu_hat[k][p] = s.mean() / h  # 年率ドリフト
        sig_hat[k][p] = s.std(ddof=1) / np.sqrt(h)
        vals.append(mu_hat[k][p])
    max_diff = max(max_diff, max(vals) - min(vals))
    # 日次の累積和（価格）に直線を当てはめた傾き
    y = np.cumsum(r.reshape(-1, 390).sum(axis=1))
    tc = t_day - t_day.mean()
    ols_hat[p] = (y - y.mean()) @ tc / (tc @ tc)

print(f"=== 1年分の1分足を{PATHS}通り。刻み方ごとの推定値 ===")
print(f"  刻み方の違いによるドリフト推定値の最大差: {max_diff:.2e}（丸め誤差）")
check("どの刻み方でもドリフト推定値が一致", 0, max_diff, 1e-12)
print(f"  {'刻み':>6s} {'1年の本数':>8s} {'μ̂の標準偏差':>10s} {'σ̂の標準偏差':>10s}")
for k, m in freqs.items():
    print(f"  {k:>6s} {MIN_PER_YEAR // m:>9,d} {mu_hat[k].std():>12.4f} {sig_hat[k].std():>12.5f}")
print(f"  理論: μ̂ の標準誤差 = σ/√T = {SIGMA:.4f}（刻み方によらない）")
print(f"  トレンド線（OLSの傾き）の標準偏差 = {ols_hat.std():.4f}（理論 σ√(6/5) = {SIGMA * np.sqrt(1.2):.4f}）")

# ---- 図
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
ax = axes[0]
n_bars = np.array([MIN_PER_YEAR // m for m in freqs.values()])
ax.semilogx(n_bars, [mu_hat[k].std() * 100 for k in freqs], "o-", color=C_ORANGE, label="ドリフト μ̂ の誤差")
ax.semilogx(n_bars, [sig_hat[k].std() * 100 for k in freqs], "s-", color=C_BLUE, label="ボラティリティ σ̂ の誤差")
ax.semilogx(n_bars, SIGMA / np.sqrt(2 * n_bars) * 100, ":", color=C_BLUE, lw=1, label="理論 σ/√(2n)")
for k, n in zip(freqs, n_bars):
    ax.annotate(k, (n, mu_hat[k].std() * 100), textcoords="offset points", xytext=(-8, 6), fontsize=8)
ax.set_xlabel("1年あたりの本数（対数）")
ax.set_ylabel("推定値の標準偏差（年率 %）")
ax.set_title("データを細かくすると σ はわかるが、μ はわからないまま")
ax.legend(fontsize=8)

ax = axes[1]
bins = np.linspace(-0.6, 0.7, 60) * 100
ax.hist(mu_hat["1分足"] * 100, bins=bins, color=C_ORANGE, alpha=0.5, label=f"1分足の平均（SD {mu_hat['1分足'].std():.1%}）")
ax.hist(mu_hat["月足"] * 100, bins=bins, histtype="step", color="k", lw=1, label="月足の平均（同じ値）")
ax.hist(ols_hat * 100, bins=bins, histtype="step", color=C_BLUE, lw=1.5, label=f"トレンド線の傾き（SD {ols_hat.std():.1%}）")
ax.axvline(MU * 100, color=C_GRAY, ls=":")
ax.set_xlabel("推定した年率ドリフト（%）")
ax.set_title(f"{PATHS}通りの推定値（真値 8%）")
ax.legend(fontsize=8)
save(fig, "v06_frequency.png")
