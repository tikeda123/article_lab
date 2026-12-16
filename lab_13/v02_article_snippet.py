"""検証2: 記事に掲載された「Pythonで表を再現する」コードをそのまま実行し、本文の数値と突き合わせる。

さらに、同じ実験を別の乱数シードで200回繰り返し、記事の実験値が「たまたま良い値」ではなく
サンプリング誤差の範囲に収まっているかを確かめる。
"""
from __future__ import annotations

from math import sqrt
from statistics import NormalDist

import numpy as np

from common import MU, SIGMA, check

print("=== 記事のコードをそのまま実行（seed=20261216）===")
rng = np.random.default_rng(20261216)
rng.standard_normal(252)
for _ in range(25):
    rng.standard_normal((20, 98280))

returns = rng.normal(0.08, 0.18, size=(100_000, 30))
row2 = returns[1, :5] * 100
print("2行目の最初の5年間（%）", np.round(row2, 2))
article_row2 = [-23.75, -14.39, 21.32, 24.75, 9.90]
for i, (a, m) in enumerate(zip(article_row2, row2), 1):
    check(f"2行目 {i}年目のリターン(%)", a, m, 0.006)

article_counts = {1: 33_018, 5: 15_954, 10: 8_077, 20: 2_327, 30: 733}
for years in (1, 5, 10, 20, 30):
    estimates = returns[:, :years].mean(axis=1)
    count = int(np.count_nonzero(estimates < 0))
    theory = NormalDist(0.08, 0.18 / sqrt(years)).cdf(0)
    check(f"{years}年 平均が負の本数", article_counts[years], count, 0)
    se = sqrt(theory * (1 - theory) / 100_000)
    print(f"         理論 {theory:.2%}、実験−理論 = {(count / 1e5 - theory) / se:+.2f} 標準誤差")

print("\n=== 別シードで200回くり返したときの誤判定率のばらつき ===")
reps = 200
rates = np.empty((reps, 5))
for k in range(reps):
    r = np.random.default_rng(1000 + k).normal(MU, SIGMA, size=(100_000, 30))
    cs = np.cumsum(r, axis=1)
    for j, years in enumerate((1, 5, 10, 20, 30)):
        rates[k, j] = np.mean(cs[:, years - 1] < 0)
for j, years in enumerate((1, 5, 10, 20, 30)):
    theory = NormalDist(MU, SIGMA / sqrt(years)).cdf(0)
    lo, hi = np.percentile(rates[:, j], [2.5, 97.5])
    art = article_counts[years] / 1e5
    inside = "範囲内" if lo <= art <= hi else "範囲外"
    print(f"  {years:>2d}年: 理論 {theory:.2%}  200回の95%幅 [{lo:.2%}, {hi:.2%}]  記事 {art:.2%} → {inside}")
