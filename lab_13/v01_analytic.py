"""検証1: 記事中の「計算で決まる数値」を、乱数を使わずに解析的に再計算する。

対象
- 冒頭: 日次2.5% → 年率約40%、年率20%との比較
- 上昇確率の表（1年〜1分）と、厳密なGBM（対数リターン）で計算した場合との差
- 「日足の約99.92%がノイズ」の表
- 向きの誤判定率（理論値）と T=(2σ/μ)^2
- 1分足でも情報が増えない: 標準誤差とクラメール・ラオ下限
- カルマンフィルタの定常ゲイン・定常誤差、126日EMAの理論RMSE
- 戦略設計の算数（期待リターン、取引コスト）
"""
from __future__ import annotations

import csv

import numpy as np

from common import DAYS, HOURS_PER_DAY, MIN_PER_YEAR, MU, OUT, SIGMA, check, phi

rows = []


def section(title):
    print(f"\n=== {title} ===")


# ---------------------------------------------------------------- 冒頭
section("冒頭の人工市場（日次2.5%）")
rows.append(check("日次2.5% の年率換算(%)", 40, 2.5 * np.sqrt(DAYS), 0.5))

# 「42日で20%以上下落」の確率。単純リターンの積で価格を作る場合、対数リターンの平均は
# およそ -σ²/2 だけ負に偏る（ボラティリティ・ドラッグ）。ここでは対数正規近似で見積もる。
for sd_d, label, art in [(0.025, "日次2.5%", 10.0), (0.20 / np.sqrt(DAYS), "年率20%", 0.35)]:
    n = 42
    pure_log = phi(np.log(0.8) / (sd_d * np.sqrt(n)))
    # 単純リターン平均ゼロ: log(1+r) の平均 ≈ -sd²/2
    drag = phi((np.log(0.8) + n * sd_d**2 / 2) / (sd_d * np.sqrt(n)))
    print(f"  {label}: 対数リターン平均ゼロなら {pure_log:.2%}、単純リターン平均ゼロなら {drag:.2%}（記事 {art}%）")
    rows.append(check(f"42日で20%以上下落する確率 {label}(%)", art, drag * 100, 0.15 if art < 1 else 1.0))

# ---------------------------------------------------------------- 上昇確率の表
section("ドリフトを知っていても、上昇確率は約51%")
horizons = {
    "1年": 1.0,
    "1か月": 1 / 12,
    "1日": 1 / DAYS,
    "1時間": 1 / (DAYS * HOURS_PER_DAY),
    "1分": 1 / MIN_PER_YEAR,
}
article_table = {
    # 区間: (ドリフト%, ノイズ%, 比, 上昇確率%)
    "1年": (8.00, 18.00, 2.25, 67.16),
    "1か月": (0.667, 5.20, 7.8, 55.10),
    "1日": (0.0317, 1.13, 35.7, 51.12),
    "1時間": (0.00488, 0.445, 91, 50.44),
    "1分": (0.0000814, 0.0574, 705, 50.06),
}
horizon_rows = []
for name, dt in horizons.items():
    drift = MU * dt
    noise = SIGMA * np.sqrt(dt)
    ratio = noise / drift
    p_add = phi(drift / noise)  # 記事のモデル: 区間リターン ~ N(μΔt, σ²Δt)
    p_gbm = phi((MU - SIGMA**2 / 2) * dt / noise)  # 厳密なGBM: P(S_{t+Δt} > S_t)
    a = article_table[name]
    rows.append(check(f"{name} ドリフト(%)", a[0], drift * 100, abs(a[0]) * 0.01))
    rows.append(check(f"{name} ノイズ(%)", a[1], noise * 100, abs(a[1]) * 0.01))
    rows.append(check(f"{name} ノイズ÷ドリフト", a[2], ratio, abs(a[2]) * 0.01))
    rows.append(check(f"{name} 上昇確率(%)", a[3], p_add * 100, 0.006))
    print(f"         参考: 厳密なGBMでの上昇確率 {p_gbm:.2%}（差 {(p_gbm - p_add) * 100:+.2f}pt）")
    horizon_rows.append([name, drift, noise, ratio, p_add, p_gbm])

# ---------------------------------------------------------------- 分散の内訳
section("「日足の約99.92%がノイズ」の表")
share_article = {"1年": 16.49, "1か月": 1.62, "1日": 0.078, "1時間": 0.012, "1分": 0.0002}
for name, dt in horizons.items():
    d2 = (MU * dt) ** 2
    v = SIGMA**2 * dt
    rows.append(check(f"{name} ドリフト二乗の割合(%)", share_article[name], d2 / (d2 + v) * 100,
                      max(share_article[name] * 0.02, 0.00005)))

# ---------------------------------------------------------------- 誤判定率
section("過去T年の平均で向きを誤る確率（理論値）")
mis_article = {1: 32.84, 5: 16.02, 10: 7.99, 20: 2.34, 30: 0.75}
for T, art in mis_article.items():
    rows.append(check(f"T={T}年 誤判定率(%)", art, phi(-MU / (SIGMA / np.sqrt(T))) * 100, 0.006))
T_star = (2 * SIGMA / MU) ** 2
rows.append(check("T=(2σ/μ)^2（年）", 20, T_star, 0.5))
# 補足: T*年で「推定値が2SEを超える」確率（検出力）は ちょうど50%
power_T_star = 1 - phi(2 - MU / (SIGMA / np.sqrt(T_star)))
T_80 = ((2 + 0.8416) * SIGMA / MU) ** 2
print(f"  補足: T={T_star:.2f}年で t>2 となる確率（検出力）= {power_T_star:.1%}")
print(f"  補足: 検出力80%（t>2 を5回に4回）に必要な年数 = {T_80:.1f}年")

# ---------------------------------------------------------------- 刻み幅と情報量
section("1分足にしても情報は増えない（標準誤差とクラメール・ラオ下限）")
for N, label in [(1, "年足"), (DAYS, "日足"), (DAYS * 13, "30分足"), (DAYS * 78, "5分足"), (MIN_PER_YEAR, "1分足")]:
    dt = 1 / N
    # 1本あたり r ~ N(μΔt, σ²Δt) が NT 本。μ に関するフィッシャー情報 = NT·Δt²/(σ²Δt) = T/σ²
    T = 1
    fisher = N * T * dt**2 / (SIGMA**2 * dt)
    se_formula = N * (SIGMA / np.sqrt(N)) / np.sqrt(N * T)
    print(f"  {label:>5s} N={N:>6d}: 記事の式 {se_formula:.4f}  CRLB^(1/2) {1 / np.sqrt(fisher):.4f}")
rows.append(check("1年の推定の標準誤差 σ/√T", 0.18, SIGMA / np.sqrt(1), 1e-12))

# ---------------------------------------------------------------- カルマンフィルタ
section("カルマンフィルタ（ドリフトがOU過程で動く市場）")
S_X = 0.10  # ドリフトの定常標準偏差（年率）
TAU = 0.5  # 相関が e^-1≈0.37 になる時間（年）
phi_d = np.exp(-1 / (TAU * DAYS))  # 日次AR(1)係数
Q = S_X**2 * (1 - phi_d**2)  # 状態ノイズ分散（年率^2）
R = (SIGMA * np.sqrt(DAYS)) ** 2  # 観測 y=252·r のノイズ分散（年率^2）
print(f"  半年後の相関 = {phi_d ** 126:.4f}（記事「約0.37」）")

# 定常リカッチ方程式（予測分散 Pm、フィルタ後分散 P）
Pm = S_X**2
for _ in range(200000):
    P = Pm * R / (Pm + R)
    Pm_new = phi_d**2 * P + Q
    if abs(Pm_new - Pm) < 1e-18:
        break
    Pm = Pm_new
K = Pm / (Pm + R)
P = Pm * R / (Pm + R)
rows.append(check("定常カルマンゲイン(%)", 0.11, K * 100, 0.01))
print(f"  ゲインの逆数 = {1 / K:.0f}（記事「およそ900分の1」）")
print(f"  フィルタ後RMSE = {np.sqrt(P) * 100:.3f}pt、 翌日予測RMSE = {np.sqrt(Pm) * 100:.3f}pt")
red_filt = 1 - P / S_X**2
red_pred = 1 - Pm / S_X**2
print(f"  MSE削減率（理論・母集団）: 当日推定 {red_filt:.2%}、翌日予測 {red_pred:.2%}（記事 6.44%）")
rows.append(check("カルマンRMSE（年率pt, 理論）", 9.63, np.sqrt(P) * 100, 0.1))
rows.append(check("「常にゼロ」RMSE（年率pt, 理論）", 9.95, S_X * 100, 0.1))
rows.append(check("カルマンMSE削減率% 記事=標本 検証=母集団", 6.44, red_filt * 100, 0.2))

# 定常カルマンフィルタは「縮小付きEMA」と同じ形になる:
#   x̂_t = a·x̂_{t-1} + K·y_t,  a = φ(1-K)  →  重みの総和 K/(1-a) が縮小率
a = phi_d * (1 - K)
print(f"  定常カルマン = 係数 a={a:.5f}（実効期間 {1 / (1 - a):.0f}日）のEMA × 縮小率 {K / (1 - a):.3f}")


# 126日EMA（pandas の span=126, α=2/127）の理論RMSE
def ema_mse(alpha, shrink=1.0):
    b = 1 - alpha
    w2 = alpha**2 / (1 - b**2)  # Σ w_k^2
    noise = shrink**2 * w2 * R
    # Var(Σ w_k x_{t-k}) と Cov(Σ w_k x_{t-k}, x_t)
    var_sm = S_X**2 * alpha**2 * (1 + b * phi_d) / ((1 - b**2) * (1 - b * phi_d))
    cov = S_X**2 * alpha / (1 - b * phi_d)
    bias = shrink**2 * var_sm - 2 * shrink * cov + S_X**2
    return noise + bias


mse_ema = ema_mse(2 / 127)
rows.append(check("126日EMA RMSE（年率pt, 理論）", 26.13, np.sqrt(mse_ema) * 100, 0.5))
rows.append(check("126日EMA MSE / ゼロのMSE（倍）", 6.9, mse_ema / S_X**2, 0.2))
# 同じEMAに最適な縮小率を掛けると
alpha = 2 / 127
best = min(((ema_mse(alpha, c), c) for c in np.linspace(0, 1, 2001)))
print(f"  126日EMAに縮小率 {best[1]:.3f} を掛けると MSE削減率 {1 - best[0] / S_X**2:.2%}（カルマン {red_filt:.2%}）")

# ---------------------------------------------------------------- 戦略の算数
section("戦略設計の算数")
rows.append(check("期待リターン 0.5×1.1−0.5×1.0 (%)", 0.05, 0.5 * 1.1 - 0.5 * 1.0, 1e-9))
rows.append(check("コスト0.04%控除後(%)", 0.01, 0.05 - 0.04, 1e-9))
rows.append(check("コスト0.06%控除後(%)", -0.01, 0.05 - 0.06, 1e-9))
rows.append(check("日足→1分足で何倍の本数か", 390, HOURS_PER_DAY * 60, 1e-9))

# ---------------------------------------------------------------- 保存
with open(OUT / "v01_analytic_checks.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["項目", "記事", "検証", "一致"])
    w.writerows(rows)
with open(OUT / "v01_up_probability.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["区間", "ドリフト", "ノイズSD", "ノイズ/ドリフト", "上昇確率(記事のモデル)", "上昇確率(厳密GBM)"])
    w.writerows(horizon_rows)
n_ok = sum(r[3] for r in rows)
print(f"\n一致 {n_ok}/{len(rows)} 項目")
