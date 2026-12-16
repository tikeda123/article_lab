"""検証3: 冒頭のクイズ「42日で20%下落したチャートの続き」と、トレンド線の錯覚。

記事の主張
- 日次2.5%・平均ゼロなら、10本に1本ほどは42日間で20%以上下落する（年率20%なら0.35%）
- 20%以上下落した9,779本で、翌日に下がった割合は50.30%（理論上はどの経路でも50%）

追加で確かめること（理解のための実験）
- 下落した経路だけを集めても、その後20日の平均はゼロのまま（ファンチャート）
- 「安値更新」「直近5日も下落」など、チャートで目につく条件で絞っても翌日は五分五分
- 平均ゼロのランダムウォークに直線を当てはめると、素朴なt検定では大半が「有意なトレンド」になる
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, C_LIGHT, C_ORANGE, binom_se, check, plt, save

SD = 0.025
N_PATH = 2_000_000
H = 42
FUT = 20

rng = np.random.default_rng(42)
print(f"=== {N_PATH:,}本 × {H + FUT}日の人工市場（日次 N(0, 2.5%) の単純リターン）===")
r = rng.normal(0.0, SD, size=(N_PATH, H + FUT)).astype(np.float32)
logp = np.cumsum(np.log1p(r, dtype=np.float32), axis=1, dtype=np.float32)
ret42 = np.expm1(logp[:, H - 1])
fell = ret42 <= -0.20
p_fell = fell.mean()
check("42日で20%以上下落する割合(%)", 10, p_fell * 100, 1.0)
print(f"         10万本あたり {p_fell * 1e5:,.0f}本 ± {binom_se(p_fell, 100_000) * 1e5:,.0f}（記事 9,779本）")

nxt = r[:, H]
p_down_cond = np.mean(nxt[fell] < 0)
n_fell = int(fell.sum())
check("下落した経路で翌日下がった割合(%)", 50.30, p_down_cond * 100, 0.5)
print(f"         {n_fell:,}本での標準誤差 ±{binom_se(0.5, n_fell):.2%}; 記事の 50.30% は n=9,779 で "
      f"{(0.5030 - 0.5) / binom_se(0.5, 9779):+.2f} 標準誤差")

# その後20日の累積リターン（下落組 vs 全体）
fut_ret = np.expm1(logp[:, H + FUT - 1] - logp[:, H - 1])
print(f"  その後20日のリターン 平均: 下落組 {fut_ret[fell].mean(dtype=np.float64):+.3%} / 全体 {fut_ret.mean(dtype=np.float64):+.3%}")
print(f"  その後20日で下がった割合: 下落組 {np.mean(fut_ret[fell] < 0):.2%} / 全体 {np.mean(fut_ret < 0):.2%}")
print("    ※ 全体でも50%を超えるのはトレンドではなく、単純リターンの複利で中央値が下がる効果（約 -σ²/2 ×日数）")

# チャートで目につく条件で絞り込む
print("\n=== チャートで目につく条件で絞り込んでも、翌日は五分五分か ===")
price = np.exp(logp[:, :H])
min_before = np.minimum.accumulate(price, axis=1)
new_low = price[:, H - 1] <= min_before[:, H - 2]  # 42日目が42日間の最安値
last5_down = np.all(r[:, H - 5:H] < 0, axis=1)
lower_lows = fell & new_low
conds = {
    "全経路": np.ones(N_PATH, bool),
    "42日で20%以上下落": fell,
    "42日目が最安値を更新": new_low,
    "20%以上下落 かつ 最安値更新": lower_lows,
    "直近5日連続で下落": last5_down,
}
cond_rows = []
for name, m in conds.items():
    n = int(m.sum())
    pdown = np.mean(nxt[m] < 0)
    mean_next = nxt[m].mean(dtype=np.float64)
    se_mean = nxt[m].std(dtype=np.float64) / np.sqrt(n)
    print(f"  {name:<22s} n={n:>9,d}  翌日下落 {pdown:6.2%}（±{binom_se(0.5, n):.2%}）  "
          f"翌日平均 {mean_next * 100:+.4f}%（t={mean_next / se_mean:+.2f}）")
    cond_rows.append((name, n, pdown))

# 過去42日リターンで翌日リターンを回帰
x = ret42 - ret42.mean()
slope = (x * nxt).sum() / (x * x).sum()
se = np.sqrt(np.sum((nxt - slope * x) ** 2) / (N_PATH - 2) / np.sum(x * x))
print(f"\n  翌日リターン = a + b×過去42日リターン: b = {slope:+.5f}（t = {slope / se:+.2f}）")

# ---------------------------------------------------------- 素朴なトレンド線のt検定
print("\n=== 平均ゼロの経路に直線を引くと、何割が「有意なトレンド」に見えるか ===")
rng2 = np.random.default_rng(7)
spurious = {}
for n_days in (42, 252):
    rr = rng2.normal(0, SD, size=(20_000, n_days))
    y = np.cumsum(rr, axis=1)
    t = np.arange(n_days, dtype=float)
    tc = t - t.mean()
    b = (y - y.mean(axis=1, keepdims=True)) @ tc / (tc @ tc)
    resid = y - y.mean(axis=1, keepdims=True) - np.outer(b, tc)
    s2 = (resid**2).sum(axis=1) / (n_days - 2)
    tstat = b / np.sqrt(s2 / (tc @ tc))
    frac = np.mean(np.abs(tstat) > 2)
    spurious[n_days] = (frac, tstat)
    print(f"  {n_days:>3d}日: |t|>2 となる割合 {frac:.1%}（正しい検定なら約5%）。|t|の中央値 {np.median(np.abs(tstat)):.1f}")

# ---------------------------------------------------------- 図
fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
ax = axes[0]
idx = np.flatnonzero(fell)[:60]
days = np.arange(H + FUT + 1)
for i in idx:
    path = 100 * np.exp(np.concatenate([[0], logp[i]]))
    ax.plot(days[: H + 1], path[: H + 1], color=C_BLUE, alpha=0.18, lw=0.8)
    ax.plot(days[H:], path[H:], color=C_ORANGE, alpha=0.18, lw=0.8)
ax.axvline(H, color="k", ls="--", lw=1)
ax.set_title("42日で20%以上下落した経路（60本）とその続き")
ax.set_xlabel("営業日")
ax.set_ylabel("価格（0日目=100）")

ax = axes[1]
rel = 100 * np.exp(logp[:, H - 1:] - logp[:, [H - 1]])
for m, col, lab in [(np.ones(N_PATH, bool), C_GRAY, "全経路"), (fell, C_ORANGE, "20%以上下落した経路")]:
    q = np.percentile(rel[m], [5, 25, 50, 75, 95], axis=0)
    d = np.arange(FUT + 1)
    ax.fill_between(d, q[0], q[4], color=col, alpha=0.15)
    ax.fill_between(d, q[1], q[3], color=col, alpha=0.25)
    ax.plot(d, rel[m].mean(axis=0, dtype=np.float64), color=col, lw=2, label=f"{lab}（平均）")
ax.axhline(100, color="k", lw=0.8)
ax.set_title("42日目を100としたその後20日の分布（5-25-75-95%）")
ax.set_xlabel("42日目からの営業日")
ax.legend(loc="upper left", fontsize=8)

ax = axes[2]
names = [c[0] for c in cond_rows]
vals = [c[2] * 100 for c in cond_rows]
errs = [196 * binom_se(0.5, c[1]) for c in cond_rows]
ax.barh(names, vals, xerr=errs, color=C_LIGHT, edgecolor=C_BLUE)
ax.axvline(50, color=C_ORANGE, lw=1.5)
ax.set_xlim(48, 52)
ax.invert_yaxis()
ax.set_title("条件ごとの「翌日に下がった割合」（95%区間）")
ax.set_xlabel("%")
save(fig, "v03_quiz.png")

fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
for ax, n_days in zip(axes, (42, 252)):
    frac, tstat = spurious[n_days]
    ax.hist(np.clip(tstat, -60, 60), bins=120, color=C_LIGHT, edgecolor=C_BLUE, lw=0.3)
    ax.axvspan(-2, 2, color=C_ORANGE, alpha=0.15)
    ax.set_title(f"ドリフトゼロ・{n_days}日の経路に引いたトレンド線のt値\n|t|>2 が {frac:.0%}（本来は5%）")
    ax.set_xlabel("素朴な回帰のt値（−60〜60で打ち切り）")
save(fig, "v03_spurious_trend.png")
