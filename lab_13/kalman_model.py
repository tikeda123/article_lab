"""ドリフトがゆっくり変わる人工市場（記事「数学的に最適な推定でも…」の節）と推定器。

市場
- 年率ドリフト μ_t は平均0・定常標準偏差 S_X=10% のOU過程（日次AR(1)）。
  相関は半年（TAU=0.5年=126営業日）で e^-1≈0.37 まで下がる。
- 日次リターン r_t = μ_t/252 + 0.18/√252·ε_t
推定は年率に直した観測 y_t = 252·r_t（ノイズの標準偏差 0.18·√252 ≈ 286%）で行う。
"""
from __future__ import annotations

import numpy as np

from common import DAYS, SIGMA

S_X = 0.10
TAU = 0.5
PHI = np.exp(-1 / (TAU * DAYS))


def params(s_x=S_X, tau=TAU, sigma=SIGMA):
    phi = np.exp(-1 / (tau * DAYS))
    q = s_x**2 * (1 - phi**2)
    r = (sigma * np.sqrt(DAYS)) ** 2
    return phi, q, r


def simulate(n_paths, n_days, rng, s_x=S_X, tau=TAU, sigma=SIGMA):
    """真のドリフト x（年率）と観測 y=252·r を返す。形は (n_days, n_paths)。"""
    phi, q, r = params(s_x, tau, sigma)
    x = np.empty((n_days, n_paths))
    x[0] = rng.normal(0, s_x, n_paths)
    eta = rng.normal(0, np.sqrt(q), (n_days, n_paths))
    for t in range(1, n_days):
        x[t] = phi * x[t - 1] + eta[t]
    y = x + rng.normal(0, np.sqrt(r), (n_days, n_paths))
    return x, y


def kalman(y, s_x=S_X, tau=TAU, sigma=SIGMA):
    """当日までの y で μ_t を推定（フィルタ後の平均）。ゲインの履歴も返す。"""
    phi, q, r = params(s_x, tau, sigma)
    n = y.shape[0]
    xh = np.zeros_like(y)
    gains = np.empty(n)
    m = np.zeros(y.shape[1])
    p = s_x**2
    for t in range(n):
        m = phi * m
        p = phi**2 * p + q
        k = p / (p + r)
        m = m + k * (y[t] - m)
        p = (1 - k) * p
        xh[t] = m
        gains[t] = k
    return xh, gains


def ema(y, span):
    """pandas の ewm(span=span, adjust=True).mean() と同じ（各列ごと）。"""
    b = 1 - 2 / (span + 1)
    out = np.empty_like(y)
    num = np.zeros(y.shape[1])
    den = 0.0
    for t in range(y.shape[0]):
        num = y[t] + b * num
        den = 1 + b * den
        out[t] = num / den
    return out


def steady_state(s_x=S_X, tau=TAU, sigma=SIGMA):
    """定常カルマンゲイン K、フィルタ後分散 P、MSE削減率 1−P/s²。"""
    phi, q, r = params(s_x, tau, sigma)
    # 予測分散 Pm の定常解: Pm = φ² Pm r/(Pm+r) + q  → 2次方程式
    a = 1.0
    b = r * (1 - phi**2) - q
    c = -q * r
    pm = (-b + np.sqrt(b * b - 4 * a * c)) / (2 * a)
    k = pm / (pm + r)
    p = (1 - k) * pm
    return k, p, 1 - p / s_x**2


def r2_continuous(s_x=S_X, tau=TAU, sigma=SIGMA):
    """連続時間近似での MSE削減率。λ = 2 s² τ / σ² だけで決まる: 1 − (2/λ)(√(1+λ) − 1)。"""
    lam = 2 * s_x**2 * tau / sigma**2
    return 1 - (2 / lam) * (np.sqrt(1 + lam) - 1)
