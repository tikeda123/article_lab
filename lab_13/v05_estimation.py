"""検証5: 「過去1年のデータでは3回に1回ドリフトの向きを誤る」「確かめるには約20年」。

記事の表（10万通りの誤判定率）は v02 で再現済み。ここでは理解のために次を加える。
- 推定値 μ̂_T の分布が T とともに細くなる様子（負の側の面積＝誤判定率）
- 「t>2（2標準誤差を超える）」となる確率＝検出力。T=(2σ/μ)²≈20年では50%しかない
- 推定の幅（95%区間）: 1年なら 8% ± 35%
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_ORANGE, MU, SIGMA, check, phi, plt, save

rng = np.random.default_rng(11)
N = 100_000
YMAX = 60
annual = rng.normal(MU, SIGMA, size=(N, YMAX))
est = np.cumsum(annual, axis=1) / np.arange(1, YMAX + 1)
Ts = np.arange(1, YMAX + 1)
se = SIGMA / np.sqrt(Ts)

mis = np.mean(est < 0, axis=0)
power = np.mean(est / se > 2, axis=0)

print("=== 観測年数ごとの誤判定率と検出力（10万通り）===")
for T in (1, 5, 10, 20, 30, 40, 60):
    i = T - 1
    print(f"  T={T:>2d}年: 向きを誤る {mis[i]:6.2%}（理論 {phi(-MU / se[i]):6.2%}）   "
          f"t>2 になる {power[i]:6.2%}（理論 {1 - phi(2 - MU / se[i]):6.2%}）   "
          f"95%区間 8% ± {1.96 * se[i]:.1%}")
check("T=20年で t>2 となる割合(%)", 50, power[19] * 100, 2.0)
T80 = int(np.argmax(power >= 0.8)) + 1
print(f"  t>2 を80%の確率で得るには {T80} 年（理論 {((2 + 0.8416) * SIGMA / MU) ** 2:.1f} 年）")

# ---- 図
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
ax = axes[0]
x = np.linspace(-0.6, 0.7, 500)
for T, col in [(1, C_GRAY), (5, C_BLUE), (20, C_ORANGE)]:
    s = SIGMA / np.sqrt(T)
    pdf = np.exp(-0.5 * ((x - MU) / s) ** 2) / (s * np.sqrt(2 * np.pi)) / 100  # 横軸1%あたりの密度
    ax.plot(x * 100, pdf, color=col, label=f"T={T}年（負になる確率 {phi(-MU / s):.0%}）")
    ax.fill_between(x[x < 0] * 100, pdf[x < 0], color=col, alpha=0.25)
    ax.hist(est[:, T - 1] * 100, bins=120, density=True, histtype="step", color=col, alpha=0.5, lw=0.6)
ax.axvline(MU * 100, color="k", lw=0.8, ls=":")
ax.axvline(0, color="k", lw=0.8)
ax.set_xlabel("推定したドリフト（年率 %）")
ax.set_ylabel("確率密度（横軸1%あたり）")
ax.set_xlim(-60, 75)
ax.set_title("過去T年の平均で推定したドリフトの分布（真値 8%）")
ax.legend(fontsize=8)

ax = axes[1]
ax.plot(Ts, mis * 100, color=C_ORANGE, label="向きを誤る（推定値<0）")
ax.plot(Ts, power * 100, color=C_BLUE, label="偶然でないと言える（t>2）")
ax.plot(Ts, 100 * phi(-MU / se), color=C_ORANGE, ls=":", lw=1)
ax.plot(Ts, 100 * (1 - phi(2 - MU / se)), color=C_BLUE, ls=":", lw=1)
ax.axvline((2 * SIGMA / MU) ** 2, color=C_GRAY, ls="--", lw=1)
ax.annotate("T=(2σ/μ)²≈20年\nここで検出力はまだ50%", ((2 * SIGMA / MU) ** 2, 50), xytext=(26, 25),
            arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=8)
ax.axhline(80, color=C_GRAY, lw=0.6, ls=":")
ax.set_xlabel("観測年数 T")
ax.set_ylabel("%")
ax.set_title("年率8%・ボラ18%のドリフトを過去データで見分ける")
ax.legend(fontsize=8, loc="center right")
save(fig, "v05_estimation.png")
