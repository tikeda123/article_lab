"""検証10: 「低相関の分散。時間の代わりに数でノイズを薄める」「似た戦略を重ねて相関が高ければ、ノイズは薄まらない」。

各戦略: 年率ドリフト8%・ボラ18%（記事と同じ微弱なシグナル）。N本を等ウェイトで束ね、
ノイズどうしの相関を ρ とする（1ファクターモデル）。
- 束ねた後のノイズ: σ_p = σ·√(ρ + (1−ρ)/N)  → N→∞ でも σ√ρ より下がらない
- 1年で向きを誤る確率、t=2 に届く年数 T=(2σ_p/μ)² を、理論とシミュレーションで比べる
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_ORANGE, MU, SIGMA, phi, plt, save

rng = np.random.default_rng(5)
Ns = np.array([1, 2, 4, 8, 16, 32, 64, 128])
rhos = [0.0, 0.1, 0.3, 0.6]
SIMS = 20_000

print("=== N本の戦略を束ねたとき、1年で向きを誤る確率 ===")
print(f"  {'ρ':>4s} " + " ".join(f"N={n:>3d}" for n in Ns))
mc = {}
for rho in rhos:
    row = []
    for n in Ns:
        common_f = rng.standard_normal(SIMS)[:, None]
        idio = rng.standard_normal((SIMS, n))
        eps = np.sqrt(rho) * common_f + np.sqrt(1 - rho) * idio
        port = (MU + SIGMA * eps).mean(axis=1)  # 1年分のリターン（等ウェイト）
        row.append(np.mean(port < 0))
    mc[rho] = np.array(row)
    print(f"  {rho:>4.1f} " + " ".join(f"{v:6.1%}" for v in row))

print("\n  理論（t=2 に届く年数）")
for rho in rhos:
    sp = SIGMA * np.sqrt(rho + (1 - rho) / Ns)
    print(f"  ρ={rho:.1f}: " + " ".join(f"N={n}:{(2 * s / MU) ** 2:5.1f}年" for n, s in zip(Ns, sp)))
print(f"  ρ=0.3 の下限（N→∞）: {(2 * SIGMA * np.sqrt(0.3) / MU) ** 2:.1f}年")

fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
cols = [C_BLUE, "#3b9cd1", C_ORANGE, C_GRAY]
N_g = np.logspace(0, np.log10(128), 100)
for rho, col in zip(rhos, cols):
    sp = SIGMA * np.sqrt(rho + (1 - rho) / N_g)
    axes[0].semilogx(N_g, 100 * phi(-MU / sp), color=col, label=f"ρ={rho}")
    axes[0].semilogx(Ns, mc[rho] * 100, "o", color=col, ms=4)
    axes[1].loglog(N_g, (2 * sp / MU) ** 2, color=col, label=f"ρ={rho}")
axes[0].set_xlabel("束ねる戦略の数 N（対数）")
axes[0].set_ylabel("1年で向きを誤る確率（%）")
axes[0].set_title("数でノイズを薄める（点はシミュレーション）")
axes[0].legend(fontsize=8)
axes[1].axhline(1, color="k", lw=0.6, ls=":")
axes[1].set_xlabel("束ねる戦略の数 N（対数）")
axes[1].set_ylabel("t=2 に届くまでの年数（対数）")
axes[1].set_title("相関が高いと、いくら束ねても年数は縮まない")
axes[1].legend(fontsize=8)
save(fig, "v10_diversification.png")
