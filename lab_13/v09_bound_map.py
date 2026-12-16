"""検証9（理解のための発展）: 「ドリフトが長く続く市場やノイズが小さい市場なら、上限も変わります」を地図にする。

カルマンフィルタで減らせるMSEの割合（＝過去データで説明できるドリフトの分散の割合 R²）は、
連続時間近似では次の1つの量 λ だけで決まる。

    λ = 2 s² τ / σ²       (s: ドリフトの振れ幅, τ: ドリフトの持続時間, σ: 日々のノイズ(年率))
    R² = 1 − (2/λ)(√(1+λ) − 1)   ≈ λ/4 （λ が小さいとき）

記事の市場は s=10%, τ=0.5年, σ=18% → λ≈0.31 → R²≈6.7%。
R²=50% にするには λ=8、つまり同じ s, σ なら τ≈13年 の持続が必要。
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_ORANGE, SIGMA, check, plt, save
from kalman_model import kalman, r2_continuous, simulate, steady_state

print("=== 連続時間の公式と、日次の定常リカッチ解の一致 ===")
rng = np.random.default_rng(3)
pts = []
for _ in range(300):
    s = np.exp(rng.uniform(np.log(0.02), np.log(0.5)))
    tau = np.exp(rng.uniform(np.log(0.05), np.log(20)))
    sig = np.exp(rng.uniform(np.log(0.08), np.log(0.6)))
    lam = 2 * s**2 * tau / sig**2
    pts.append((lam, steady_state(s, tau, sig)[2], r2_continuous(s, tau, sig)))
pts = np.array(pts)
print(f"  300通りの (s, τ, σ) で |離散 − 連続| の最大 = {np.max(np.abs(pts[:, 1] - pts[:, 2])):.4f}")
check("記事の市場の R²（連続近似, %）", 6.44, r2_continuous() * 100, 0.4)
print(f"  記事の市場: λ = {2 * 0.1**2 * 0.5 / SIGMA**2:.3f}")

print("\n=== シミュレーションでの確認（各2,000通り×12年）===")
cases = [(0.10, 0.5, "記事の市場"), (0.10, 5.0, "持続10倍"), (0.30, 0.5, "振れ幅3倍"), (0.05, 0.1, "短く小さい")]
mc = []
for s, tau, lab in cases:
    x, y = simulate(2000, 12 * 252, np.random.default_rng(int(s * 1000 + tau * 10)), s_x=s, tau=tau)
    xk, _ = kalman(y, s_x=s, tau=tau)
    burn = 4 * 252
    mse_k = np.mean((xk[burn:] - x[burn:]) ** 2)
    red = 1 - mse_k / s**2  # 定常分散 s² を基準にする（標本の x² 平均は τ が長いと大きくぶれる）
    red_sample = 1 - mse_k / np.mean(x[burn:] ** 2)
    th = steady_state(s, tau)[2]
    mc.append((2 * s**2 * tau / SIGMA**2, red))
    sr = np.sqrt(th) * s / SIGMA
    print(f"  {lab:<8s} s={s:.2f} τ={tau:>4}年: 実験 {red:6.2%}（標本分散基準 {red_sample:6.2%}） 理論 {th:6.2%}  "
          f"最適推定で得られるSR {sr:.2f} → t=2確認に {(2 / sr) ** 2:,.0f}年")

lam_half = 8.0
print(f"\n  R²=50% に必要な λ = {lam_half}（s=10%, σ=18% なら τ = {lam_half * SIGMA**2 / (2 * 0.01):.1f}年）")

# ---- 図
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
ax = axes[0]
tau_g = np.logspace(np.log10(0.02), np.log10(30), 200)
s_g = np.logspace(np.log10(0.01), np.log10(0.5), 200)
TT, SS = np.meshgrid(tau_g, s_g)
R2 = r2_continuous(SS, TT, SIGMA)
cf = ax.contourf(TT, SS * 100, R2 * 100, levels=[0, 1, 2, 5, 10, 20, 30, 50, 70, 90, 100], cmap="Blues")
cs = ax.contour(TT, SS * 100, R2 * 100, levels=[1, 5, 10, 25, 50, 75], colors="k", linewidths=0.6)
ax.clabel(cs, fmt="%d%%", fontsize=8)
fig.colorbar(cf, ax=ax, label="過去データで減らせるMSEの割合 R²（%）")
ax.plot(0.5, 10, "o", color=C_ORANGE, ms=9, mec="k")
ax.annotate("記事の市場\n(τ=0.5年, s=10%)", (0.5, 10), xytext=(0.06, 25), color="k", fontsize=9,
            arrowprops=dict(arrowstyle="->"))
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("ドリフトの持続時間 τ（年, 対数）")
ax.set_ylabel("ドリフトの振れ幅 s（年率 %, 対数）")
ax.set_title(f"取り出せる情報の上限（ノイズ σ={SIGMA:.0%}）")

ax = axes[1]
lam_g = np.logspace(-3, 3, 300)
ax.semilogx(lam_g, (1 - (2 / lam_g) * (np.sqrt(1 + lam_g) - 1)) * 100, color=C_BLUE, lw=2,
            label="R² = 1 − (2/λ)(√(1+λ) − 1)")
ax.semilogx(lam_g, np.minimum(lam_g / 4, 1) * 100, color=C_GRAY, ls=":", label="近似 λ/4")
ax.scatter(pts[:, 0], pts[:, 1] * 100, s=8, color=C_ORANGE, alpha=0.6, label="日次リカッチ解（ランダムな s, τ, σ）")
mc = np.array(mc)
ax.scatter(mc[:, 0], mc[:, 1] * 100, s=60, marker="*", color="k", label="シミュレーション")
ax.axvline(2 * 0.01 * 0.5 / SIGMA**2, color=C_ORANGE, lw=0.8, ls="--")
ax.set_ylim(0, 100)
ax.set_xlabel("λ = 2 s² τ / σ²（対数）")
ax.set_ylabel("R²（%）")
ax.set_title("上限は λ ひとつで決まる")
ax.legend(fontsize=8, loc="upper left")
save(fig, "v09_bound_map.png")
