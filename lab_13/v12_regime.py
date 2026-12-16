"""理解のための実験12: 「最適」は前提つき。ドリフトが2つの状態を行き来する市場では？

記事の「どんな手法でも下回れない」は、線形・正規分布の前提のもとでの話（本文にも明記）。
前提を崩して、ドリフトが +10% と −10% を確率的に切り替わる市場（2状態マルコフ連鎖）を作る。
定常標準偏差 10%、自己相関 e^(−t/0.5年) は記事の市場と同じにそろえる（2次モーメントが同じ）。

- カルマンフィルタ（記事と同じパラメータ）: この市場でも「最良の線形推定」
- 2状態の非線形フィルタ（HMMの前向きフィルタ）: 正しいモデルを知っていれば、こちらが真の最適
→ 前提が崩れるとカルマンは最適でなくなる。ただし差は小さく、ノイズの壁はほとんど動かない。
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_ORANGE, DAYS, SIGMA, plt, save
from kalman_model import S_X, TAU, kalman

N_PATHS, N_DAYS, BURN = 2000, 10 * DAYS, DAYS
rng = np.random.default_rng(12)
# 対称2状態: 自己相関 = (1−2p)^t。e^(−1/(τ·252)) に合わせる
p_sw = (1 - np.exp(-1 / (TAU * DAYS))) / 2
R = (SIGMA * np.sqrt(DAYS)) ** 2

state = np.empty((N_DAYS, N_PATHS))
state[0] = rng.choice([-1.0, 1.0], N_PATHS)
flips = rng.random((N_DAYS, N_PATHS)) < p_sw
for t in range(1, N_DAYS):
    state[t] = np.where(flips[t], -state[t - 1], state[t - 1])
x = S_X * state
y = x + rng.normal(0, np.sqrt(R), x.shape)

xk, _ = kalman(y)

# HMM 前向きフィルタ: π_t = P(状態=+ | y_1..y_t)
pi = np.full(N_PATHS, 0.5)
xh = np.empty_like(x)
for t in range(N_DAYS):
    prior = pi * (1 - p_sw) + (1 - pi) * p_sw
    lp = np.exp(-0.5 * (y[t] - S_X) ** 2 / R)
    lm = np.exp(-0.5 * (y[t] + S_X) ** 2 / R)
    pi = prior * lp / (prior * lp + (1 - prior) * lm)
    xh[t] = S_X * (2 * pi - 1)

sl = slice(BURN, None)
mse0 = np.mean(x[sl] ** 2)
mk = np.mean((xk[sl] - x[sl]) ** 2)
mh = np.mean((xh[sl] - x[sl]) ** 2)
hit_k = np.mean(np.sign(xk[sl]) == state[sl])
hit_h = np.mean(np.sign(xh[sl]) == state[sl])
print(f"=== 2状態の市場（±10%, 平均滞在 {1 / p_sw / DAYS:.1f}年, {N_PATHS}通り×9年）===")
print(f"  常にゼロ           RMSE {np.sqrt(mse0) * 100:.2f}pt")
print(f"  カルマン（線形）   RMSE {np.sqrt(mk) * 100:.2f}pt  削減率 {1 - mk / mse0:6.2%}  状態の的中率 {hit_k:.1%}")
print(f"  HMMフィルタ        RMSE {np.sqrt(mh) * 100:.2f}pt  削減率 {1 - mh / mse0:6.2%}  状態の的中率 {hit_h:.1%}")
print(f"  非線形フィルタによる上積み: MSE削減率 +{(mk - mh) / mse0:.2%}pt")

fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
d = np.arange(BURN, BURN + 3 * DAYS)
i = 3
axes[0].plot(d, np.cumsum(y[d, i] / DAYS) * 100, color=C_BLUE)
axes[0].set_ylabel("累積リターン (%)")
axes[0].set_title("ドリフトが ±10% を切り替わる市場（観測できるのは上段だけ）")
axes[1].plot(d, x[d, i] * 100, color=C_GRAY, label="真のドリフト")
axes[1].plot(d, xk[d, i] * 100, color=C_ORANGE, label=f"カルマン（削減率 {1 - mk / mse0:.1%}）")
axes[1].plot(d, xh[d, i] * 100, color=C_BLUE, label=f"HMMフィルタ（削減率 {1 - mh / mse0:.1%}）")
axes[1].set_ylabel("年率 (%)")
axes[1].set_xlabel("営業日")
axes[1].legend(fontsize=8, loc="lower left")
save(fig, "v12_regime.png")

# ---- 追加: シグナルが強いと、非線形フィルタの上積みは大きくなるか
print("\n=== ドリフトの振れ幅を変えた比較（各2,000通り×9年）===")
for s_amp in (0.10, 0.30, 0.60):
    xs = s_amp * state
    ys = xs + rng.normal(0, np.sqrt(R), xs.shape)
    k_est, _ = kalman(ys, s_x=s_amp)
    pi = np.full(N_PATHS, 0.5)
    h_est = np.empty_like(xs)
    for t in range(N_DAYS):
        prior = pi * (1 - p_sw) + (1 - pi) * p_sw
        lp = np.exp(-0.5 * (ys[t] - s_amp) ** 2 / R)
        lm = np.exp(-0.5 * (ys[t] + s_amp) ** 2 / R)
        pi = prior * lp / (prior * lp + (1 - prior) * lm)
        h_est[t] = s_amp * (2 * pi - 1)
    m0 = np.mean(xs[sl] ** 2)
    rk = 1 - np.mean((k_est[sl] - xs[sl]) ** 2) / m0
    rh = 1 - np.mean((h_est[sl] - xs[sl]) ** 2) / m0
    print(f"  ±{s_amp:.0%}: カルマン {rk:6.2%}  HMM {rh:6.2%}  上積み {rh - rk:+.2%}pt")
