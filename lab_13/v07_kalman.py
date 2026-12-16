"""検証7: 「数学的に最適な推定でも、誤差は約6%しか減らない」。

記事の実験: 10年分の市場を1,000通り作り、最初の1年を除いた毎日の誤差を集計。
  常にゼロ 9.95pt / 126日EMA 26.13pt（MSE 約6.9倍）/ カルマン 9.63pt（MSE 約6.4%減, 本文では6.44%）
  369営業日目のカルマンゲイン ≈ 0.11%（約900分の1）

ここでの検証
1. 同じ設定を独立に組んで再現する
2. 1,000通りの実験を40回くり返し、「MSE削減率」のサンプリング分布を見る（記事の6.44%は範囲内か）
3. 母集団での値（定常リカッチ方程式）と比べる
4. 理解のために: 定常カルマン = 「約111日のEMA × 0.126」であることを確かめる
5. 発展: 売買シグナルとして見ると、EMAとカルマンの差はMSEほど大きくない（相関・シャープレシオ）
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_ORANGE, DAYS, SIGMA, check, plt, save
from kalman_model import PHI, S_X, ema, kalman, simulate, steady_state

N_PATHS, N_DAYS, BURN = 1000, 10 * DAYS, DAYS
K_ss, P_ss, red_ss = steady_state()


def evaluate(x, y):
    xk, gains = kalman(y)
    xe = ema(y, 126)
    sl = slice(BURN, None)
    mse0 = np.mean(x[sl] ** 2)
    msek = np.mean((xk[sl] - x[sl]) ** 2)
    msee = np.mean((xe[sl] - x[sl]) ** 2)
    return dict(mse0=mse0, msek=msek, msee=msee, xk=xk, xe=xe, gains=gains)


print("=== 1. 記事と同じ設定（1,000通り×10年、最初の1年を除く）===")
x, y = simulate(N_PATHS, N_DAYS, np.random.default_rng(1))
res = evaluate(x, y)
check("常にゼロ RMSE（年率pt）", 9.95, np.sqrt(res["mse0"]) * 100, 0.3)
check("126日EMA RMSE（年率pt）", 26.13, np.sqrt(res["msee"]) * 100, 0.5)
check("カルマン RMSE（年率pt）", 9.63, np.sqrt(res["msek"]) * 100, 0.3)
check("EMAのMSE ÷ ゼロのMSE（倍）", 6.9, res["msee"] / res["mse0"], 0.3)
check("カルマンのMSE削減率(%)", 6.44, (1 - res["msek"] / res["mse0"]) * 100, 0.6)
check("369営業日目のカルマンゲイン(%)", 0.11, res["gains"][368] * 100, 0.01)
print(f"  定常ゲイン {K_ss:.5f}（1/{1 / K_ss:.0f}）、母集団でのMSE削減率 {red_ss:.2%}")

print("\n=== 2. 1,000通りの実験を40回くり返す ===")
reds, ratios_e = [], []
for k in range(40):
    xx, yy = simulate(N_PATHS, N_DAYS, np.random.default_rng(100 + k))
    rr = evaluate(xx, yy)
    reds.append(1 - rr["msek"] / rr["mse0"])
    ratios_e.append(rr["msee"] / rr["mse0"])
reds = np.array(reds)
lo, hi = np.percentile(reds, [2.5, 97.5])
print(f"  MSE削減率: 平均 {reds.mean():.2%}、40回の95%幅 [{lo:.2%}, {hi:.2%}]、母集団 {red_ss:.2%}、記事 6.44%")
print(f"  EMA/ゼロ: 平均 {np.mean(ratios_e):.2f}倍、幅 [{np.min(ratios_e):.2f}, {np.max(ratios_e):.2f}]")
z = (0.0644 - reds.mean()) / reds.std(ddof=1)
print(f"  記事の6.44%は、くり返し実験の平均から {z:+.2f} 標準偏差の位置")

print("\n=== 4. 定常カルマンは「縮めたEMA」===")
a = PHI * (1 - K_ss)
span_equiv = 2 / (1 - a) - 1
shrink = K_ss / (1 - a)
print(f"  x̂_t = {a:.5f}·x̂_(t-1) + {K_ss:.5f}·y_t  →  span {span_equiv:.0f} のEMA × {shrink:.3f}")
xe_eq = ema(y, span_equiv) * shrink
diff = np.sqrt(np.mean((xe_eq[BURN:] - res["xk"][BURN:]) ** 2))
print(f"  カルマンと「span {span_equiv:.0f}のEMA×{shrink:.3f}」の差のRMS = {diff * 100:.3f}pt（推定値の振れ幅 "
      f"{res['xk'][BURN:].std() * 100:.2f}pt）")

print("\n=== 5. 売買シグナルとして比べる（翌日リターンに対する成績）===")
r_next = y[BURN + 1:] / DAYS  # 翌日の日次リターン
x_next = x[BURN + 1:]
signals = {
    "オラクル（真のドリフト）": x[BURN + 1:],
    "カルマン": res["xk"][BURN:-1],
    "126日EMA": res["xe"][BURN:-1],
    "126日EMA×0.093（最適縮小）": res["xe"][BURN:-1] * 0.093,
}
COST_ONEWAY = 0.0002  # 片道0.02%（往復0.04%）
print(f"  {'シグナル':<22s} {'真値との相関':>8s} {'MSE(pt²)':>9s} {'比例SR':>7s} {'符号SR':>7s} "
      f"{'反転/年':>7s} {'符号SR(コスト後)':>12s}")
sig_rows = []
for name, s in signals.items():
    corr = np.corrcoef(s.ravel(), x_next.ravel())[0, 1]
    mse = np.mean((s - x_next) ** 2) * 1e4
    pnl_lin = (s * r_next).ravel()
    sr_lin = pnl_lin.mean() / pnl_lin.std() * np.sqrt(DAYS)
    w = np.sign(s)
    pnl_sgn = w * r_next
    flips = np.abs(np.diff(w, axis=0))  # 0 か 2
    turnover = flips.sum() / 2 / (w.shape[0] / DAYS) / w.shape[1]
    net = pnl_sgn[1:] - COST_ONEWAY * flips
    sr_sgn = pnl_sgn.mean() / pnl_sgn.std() * np.sqrt(DAYS)
    sr_net = net.mean() / net.std() * np.sqrt(DAYS)
    print(f"  {name:<22s} {corr:>10.3f} {mse:>9.1f} {sr_lin:>7.3f} {sr_sgn:>7.3f} {turnover:>7.1f} {sr_net:>12.3f}")
    sig_rows.append((name, corr, sr_lin))
print(f"  理論: 比例SRの上限（オラクル）= s/σ = {S_X / SIGMA:.3f}、カルマン = √(削減率)·s/σ = "
      f"{np.sqrt(red_ss) * S_X / SIGMA:.3f}")
print(f"  カルマンのSRを t=2 で確かめるのに必要な年数 ≈ (2/SR)² = {(2 / (np.sqrt(red_ss) * S_X / SIGMA)) ** 2:.0f}年")

# ---- 図1: 記事の図の再現 + 縮めたEMA
i = 0
d = np.arange(BURN, BURN + 3 * DAYS)
fig, axes = plt.subplots(4, 1, figsize=(11, 11), sharex=True)
axes[0].plot(d, np.cumsum(y[d, i] / DAYS) * 100, color=C_BLUE)
axes[0].set_ylabel("累積リターン (%)")
axes[0].set_title("観測できるのはこれだけ（1本目の市場、2〜4年目）")
for ax, est, lab in [(axes[1], res["xe"], "126日EMA"), (axes[2], res["xk"], "カルマンフィルタ")]:
    ax.plot(d, x[d, i] * 100, color=C_GRAY, lw=1, label="真のドリフト")
    ax.plot(d, est[d, i] * 100, color=C_ORANGE, lw=1.5, label=lab)
    ax.set_ylim(-75, 75)
    ax.set_ylabel("年率 (%)")
    ax.legend(loc="upper right", fontsize=8, ncol=2)
ax = axes[3]
ax.plot(d, x[d, i] * 100, color=C_GRAY, lw=1, label="真のドリフト")
ax.plot(d, res["xk"][d, i] * 100, color=C_ORANGE, lw=2.5, alpha=0.6, label="カルマン")
ax.plot(d, xe_eq[d, i] * 100, color="k", lw=0.8, ls="--", label=f"span{span_equiv:.0f}のEMA × {shrink:.3f}")
ax.set_ylim(-30, 30)
ax.set_ylabel("年率 (%)")
ax.set_xlabel("営業日")
ax.legend(loc="upper right", fontsize=8, ncol=3)
ax.set_title("定常カルマンフィルタは「縮めたEMA」と重なる")
save(fig, "v07_kalman_paths.png")

# ---- 図2: 削減率のサンプリング分布 + 散布
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
ax = axes[0]
ax.hist(reds * 100, bins=15, color="#cfdde3", edgecolor=C_BLUE)
ax.axvline(red_ss * 100, color=C_BLUE, lw=2, label=f"母集団（理論）{red_ss:.2%}")
ax.axvline(6.44, color=C_ORANGE, lw=2, ls="--", label="記事 6.44%")
ax.set_xlabel("カルマンのMSE削減率（%）")
ax.set_title("1,000通り×10年の実験を40回くり返した分布")
ax.legend(fontsize=8)
ax = axes[1]
sl = (slice(BURN, None, 25), slice(0, 200))
ax.scatter(x[sl].ravel() * 100, res["xe"][sl].ravel() * 100, s=2, alpha=0.15, color=C_GRAY, label="126日EMA")
ax.scatter(x[sl].ravel() * 100, res["xk"][sl].ravel() * 100, s=2, alpha=0.25, color=C_ORANGE, label="カルマン")
lim = [-40, 40]
ax.plot(lim, lim, "k:", lw=0.8)
ax.set_xlim(lim)
ax.set_ylim(-80, 80)
ax.set_xlabel("真のドリフト（年率 %）")
ax.set_ylabel("推定値（年率 %）")
c_e, c_k = sig_rows[2][1], sig_rows[1][1]
ax.set_title(f"真値との相関: EMA {c_e:.2f} / カルマン {c_k:.2f}\n（差は主に「縮めるかどうか」）")
ax.legend(fontsize=8, markerscale=4)
save(fig, "v07_kalman_stats.png")
