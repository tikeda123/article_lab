"""検証8: 「当日までのリターンだけを使う限り、機械学習を含めどんな手法でも、平均二乗誤差でこれを下回ることはできない」。

カルマンフィルタ（パラメータ既知）に、さまざまな推定器を挑ませる。学習用と評価用は別の市場。
- EMA・単純移動平均: 期間を総当たりし、縮小率も学習データで最適化
- リッジ回帰: 過去504日を21日ずつのブロック平均にした24特徴量（線形フィルタを学習）
- 勾配ブースティング・ニューラルネット: 複数期間の移動平均など32特徴量
  ※ 学習のラベルに「真のドリフト」を使う。現実には観測できないので、機械学習にかなり有利な条件
- 現実的な学習: ラベルを「翌日の年率リターン」にしたリッジ回帰
- パラメータを誤ったカルマンフィルタ（ドリフトの大きさ・持続を2倍/半分に誤る）
"""
from __future__ import annotations

import time

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from common import C_BLUE, C_GRAY, C_LIGHT, C_ORANGE, DAYS, plt, save
from kalman_model import S_X, TAU, ema, kalman, simulate

N_TRAIN, N_TEST, N_DAYS, WARM = 300, 300, 10 * DAYS, 2 * DAYS
x_tr, y_tr = simulate(N_TRAIN, N_DAYS, np.random.default_rng(501))
x_te, y_te = simulate(N_TEST, N_DAYS, np.random.default_rng(502))
ev = slice(WARM, None)


def mse(est, x):
    return float(np.mean((est[ev] - x[ev]) ** 2))


def rolling_mean(y, w):
    c = np.vstack([np.zeros((1, y.shape[1])), np.cumsum(y, axis=0)])
    out = np.full_like(y, np.nan)
    out[w - 1:] = (c[w:] - c[:-w]) / w
    return out


def features(y):
    feats = []
    for w in (5, 10, 21, 42, 63, 126, 189, 252, 378, 504):
        feats.append(rolling_mean(y, w))
    for span in (21, 63, 126, 252, 504):
        feats.append(ema(y, span))
    n = y.shape[0]
    c = np.vstack([np.zeros((1, y.shape[1])), np.cumsum(y, axis=0)])  # c[i] = y[0]+…+y[i-1]
    for j in range(24):  # j番目のブロック = 日付 t-21j-20 〜 t-21j の平均（過去504日）
        hi, lo = 21 * j, 21 * (j + 1)
        out = np.full_like(y, np.nan)
        out[lo - 1:] = (c[lo - hi: n - hi + 1] - c[0: n - lo + 1]) / 21
        feats.append(out)
    return np.stack(feats, axis=-1)  # (days, paths, n_feat)


F_tr, F_te = features(y_tr), features(y_te)
block_cols = list(range(15, 39))
X_tr = F_tr[WARM:].reshape(-1, F_tr.shape[-1])
X_te = F_te[WARM:].reshape(-1, F_te.shape[-1])
t_tr = x_tr[WARM:].ravel()
assert not np.isnan(X_tr).any() and not np.isnan(X_te).any()

# ブロック特徴量が正しいかの確認: 0番目のブロックは直近21日平均と一致するはず
assert np.allclose(F_te[WARM:, :, 15], F_te[WARM:, :, 2])

results = {}
xk_te, _ = kalman(y_te)
mse0 = float(np.mean(x_te[ev] ** 2))
results["カルマン（正しいパラメータ）"] = mse(xk_te, x_te)


def put(name, pred_te):
    est = np.full_like(x_te, np.nan)
    est[WARM:] = pred_te.reshape(-1, N_TEST)
    results[name] = mse(est, x_te)


# 1) EMA / SMA を総当たり + 縮小率（学習データで最適化）
best = {}
for kind, fn, grid in (("EMA", ema, [10, 21, 42, 63, 126, 189, 252, 378, 504, 756, 1008]),
                       ("SMA", rolling_mean, [21, 42, 63, 126, 189, 252, 378, 504])):
    rows = []
    for g in grid:
        e_tr, e_te = fn(y_tr, g)[WARM:], fn(y_te, g)[WARM:]
        c = float(np.sum(e_tr * x_tr[WARM:]) / np.sum(e_tr * e_tr))
        rows.append((float(np.mean((c * e_te - x_te[WARM:]) ** 2)), g, c,
                     float(np.mean((e_te - x_te[WARM:]) ** 2))))
    rows.sort()
    best[kind] = rows
    m, g, c, raw = rows[0]
    results[f"{kind}（最良: 期間{g}・縮小{c:.3f}）"] = m
    if kind == "EMA":
        raw126 = [r for r in rows if r[1] == 126][0]
        results["126日EMA（縮小なし, 記事の比較例）"] = raw126[3]

# 2) リッジ回帰（ブロック平均24特徴量 = 学習した線形フィルタ）
ridge = make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(X_tr[:, block_cols], t_tr)
put("リッジ回帰（過去504日の線形フィルタ）", ridge.predict(X_te[:, block_cols]))

# 3) 勾配ブースティング（全特徴量, 真のドリフトをラベルに）
t0 = time.time()
hgb = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                    l2_regularization=1.0, random_state=0).fit(X_tr, t_tr)
put("勾配ブースティング（真値ラベル）", hgb.predict(X_te))
print(f"  勾配ブースティング学習 {time.time() - t0:.0f}秒")

# 4) ニューラルネット（全特徴量, 真のドリフトをラベルに）
t0 = time.time()
sub = np.random.default_rng(0).choice(len(X_tr), 200_000, replace=False)
mlp = make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 32), alpha=1e-3, max_iter=60,
                                                   early_stopping=True, random_state=0))
mlp.fit(X_tr[sub], t_tr[sub])
put("ニューラルネット（真値ラベル）", mlp.predict(X_te))
print(f"  ニューラルネット学習 {time.time() - t0:.0f}秒")

# 5) 現実的な学習: ラベルは翌日の年率リターン（真のドリフトは使わない）
y_next = y_tr[WARM + 1:].ravel()
ridge_real = make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(
    F_tr[WARM:-1].reshape(-1, F_tr.shape[-1]), y_next)
put("リッジ回帰（翌日リターンをラベルに）", ridge_real.predict(X_te))

# 6) パラメータを誤ったカルマン
for s_x, tau, lab in ((0.05, TAU, "ドリフトの大きさを半分に誤る"), (0.20, TAU, "ドリフトの大きさを2倍に誤る"),
                      (S_X, 0.25, "持続を半分に誤る"), (S_X, 1.0, "持続を2倍に誤る")):
    est, _ = kalman(y_te, s_x=s_x, tau=tau)
    results[f"カルマン（{lab}）"] = mse(est, x_te)

results["常にゼロ"] = mse0

print(f"\n=== 評価用の市場（{N_TEST}通り×8年）での平均二乗誤差 ===")
k_mse = results["カルマン（正しいパラメータ）"]
order = sorted(results.items(), key=lambda kv: kv[1])
for name, m in order:
    print(f"  {name:<38s} RMSE {np.sqrt(m) * 100:6.2f}pt  削減率 {1 - m / mse0:+7.2%}  "
          f"カルマン比 {m / k_mse:6.3f}")
beaten = [n for n, m in results.items() if m < k_mse and not n.startswith("カルマン（正しい")]
print(f"\n  カルマンより小さいMSE: {beaten if beaten else 'なし'}")
for n in beaten:
    print(f"    {n}: カルマン比 {results[n] / k_mse:.4f}（サンプル誤差の範囲かを要確認）")

# ---- 図
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw=dict(width_ratios=[1.4, 1]))
ax = axes[0]
names = [n for n, _ in order if not n.startswith("126日EMA")]
vals = [(1 - results[n] / mse0) * 100 for n in names]
cols = [C_ORANGE if n.startswith("カルマン（正しい") else (C_GRAY if n == "常にゼロ" else C_LIGHT) for n in names]
ax.barh(names, vals, color=cols, edgecolor=C_BLUE, lw=0.5)
ax.axvline((1 - k_mse / mse0) * 100, color=C_ORANGE, lw=1)
ax.invert_yaxis()
ax.set_xlabel("「常にゼロ」に対するMSE削減率（%）")
ema_raw = (1 - results["126日EMA（縮小なし, 記事の比較例）"] / mse0) * 100
ax.set_title(f"カルマンフィルタに挑む（126日EMA・縮小なし は {ema_raw:.0f}% で枠外）", fontsize=10)
ax.tick_params(axis="y", labelsize=8)
ax.set_xlim(min(vals) - 1, max(vals) + 1)

ax = axes[1]
for kind, col in (("EMA", C_ORANGE), ("SMA", C_BLUE)):
    rows = sorted(best[kind], key=lambda r: r[1])
    ax.plot([r[1] for r in rows], [(1 - r[0] / mse0) * 100 for r in rows], "o-", color=col,
            label=f"{kind}×最適縮小")
ax.axhline((1 - k_mse / mse0) * 100, color="k", ls="--", lw=1, label="カルマン")
ax.set_xscale("log")
ax.set_xlabel("期間（日, 対数）")
ax.set_ylabel("MSE削減率（%）")
ax.set_title("期間を選んで縮めれば、移動平均もカルマンに迫る")
ax.legend(fontsize=8)
save(fig, "v08_beat_kalman.png")
