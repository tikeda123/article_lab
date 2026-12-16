"""検証4: 「ドリフトを正確に知っていても、明日の上昇確率は約51%」を1分足のシミュレーションで確かめる。

400年分の1分足（3,931万本）を作り、それを1時間・1日・1か月・1年に足し上げて、
各区間で「上がった割合」を数える。記事のモデル（区間リターンを足し合わせる正規分布）と、
価格が厳密なGBM（対数価格がドリフト μ−σ²/2）の場合の両方で行う。

理解のための見せ方: 「真のドリフトを知るオラクル」が毎回買っても、
1日単位では51%しか当たらないが、1年単位では67%当たる。
"""
from __future__ import annotations

import numpy as np

from common import (C_BLUE, C_GRAY, C_ORANGE, DAYS, MIN_PER_YEAR, MU, SIGMA, binom_se, check, phi,
                    plt, save)

YEARS = 400
dt = 1 / MIN_PER_YEAR
rng = np.random.default_rng(2026)

agg = {"1分": 1, "1時間": 60, "1日": 390, "1か月": 390 * 21, "1年": MIN_PER_YEAR}
article = {"1分": 50.06, "1時間": 50.44, "1日": 51.12, "1か月": 55.10, "1年": 67.16}
up = {model: {k: [0, 0] for k in agg} for model in ("additive", "gbm")}

for y in range(YEARS):
    eps = rng.standard_normal(MIN_PER_YEAR)
    for model, mu_eff in (("additive", MU), ("gbm", MU - SIGMA**2 / 2)):
        r = mu_eff * dt + SIGMA * np.sqrt(dt) * eps
        for k, m in agg.items():
            s = r.reshape(-1, m).sum(axis=1)
            up[model][k][0] += int(np.count_nonzero(s > 0))
            up[model][k][1] += s.size

print(f"=== {YEARS}年分の1分足から、区間ごとの上昇確率を数える ===")
rows = []
for k, m in agg.items():
    T = m * dt
    p_add = phi(MU * T / (SIGMA * np.sqrt(T)))
    p_gbm = phi((MU - SIGMA**2 / 2) * T / (SIGMA * np.sqrt(T)))
    c_add, n = up["additive"][k]
    c_gbm, _ = up["gbm"][k]
    se = binom_se(0.5, n)
    check(f"{k} 上昇確率(%) 足し合わせモデル", article[k], c_add / n * 100, max(3 * se * 100, 0.01))
    print(f"         n={n:,}  理論 {p_add:.3%}  標準誤差 {se:.3%} | GBM: 実験 {c_gbm / n:.3%} 理論 {p_gbm:.3%}")
    rows.append((k, T, n, c_add / n, p_add, c_gbm / n, p_gbm))

# ---- 図: 区間の長さと上昇確率
T_grid = np.logspace(np.log10(dt), np.log10(30), 300)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
ax = axes[0]
ax.semilogx(T_grid * DAYS, 100 * phi(MU * np.sqrt(T_grid) / SIGMA), color=C_BLUE, label="記事のモデル（理論）")
ax.semilogx(T_grid * DAYS, 100 * phi((MU - SIGMA**2 / 2) * np.sqrt(T_grid) / SIGMA), color=C_ORANGE,
            ls="--", label="厳密なGBM（理論）")
for k, T, n, pa, _, pg, _ in rows:
    e = 196 * binom_se(pa, n)
    ax.errorbar(T * DAYS, pa * 100, yerr=e, fmt="o", color=C_BLUE, ms=5, capsize=3)
    ax.errorbar(T * DAYS, pg * 100, yerr=e, fmt="s", color=C_ORANGE, ms=4, capsize=3)
    ax.annotate(k, (T * DAYS, pa * 100), textcoords="offset points", xytext=(4, 6), fontsize=8)
ax.axhline(50, color="k", lw=0.7)
ax.set_xlabel("区間の長さ（営業日, 対数）")
ax.set_ylabel("ドリフトを知るオラクルが当たる確率 (%)")
ax.set_title("真のドリフトを知っていても、短い区間ではほぼコイン投げ")
ax.legend(fontsize=8)

ax = axes[1]
ratio = SIGMA / (MU * np.sqrt(T_grid))
ax.loglog(T_grid * DAYS, ratio, color=C_BLUE)
for k, m in agg.items():
    T = m * dt
    ax.plot(T * DAYS, SIGMA / (MU * np.sqrt(T)), "o", color=C_BLUE)
    ax.annotate(f"{k}: {SIGMA / (MU * np.sqrt(T)):.1f}倍", (T * DAYS, SIGMA / (MU * np.sqrt(T))),
                textcoords="offset points", xytext=(5, 3), fontsize=8)
ax.axhline(1, color=C_GRAY, lw=0.8, ls=":")
ax.set_xlabel("区間の長さ（営業日, 対数）")
ax.set_ylabel("ノイズの標準偏差 ÷ ドリフト")
ax.set_title("区間を1/4にすると、ノイズ÷ドリフトは2倍になる（傾き −1/2）")
save(fig, "v04_horizon.png")
