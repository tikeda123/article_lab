"""有名なテクニカル手法 13個。設定は教科書の標準値に固定し、成績を見て変えない。

どの関数も「その足の終値まで」の情報だけで、持ち高（+1 買い / -1 売り / 0 なし）を返す。
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def sma(x, n):
    return pd.Series(x).rolling(n).mean().values


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().values


def highest(x, n):
    return pd.Series(x).rolling(n).max().values


def lowest(x, n):
    return pd.Series(x).rolling(n).min().values


def shift(x, n):
    return np.r_[np.full(n, np.nan), x[:-n]]


def side_of(a, b):
    """a が b より上なら買い、下なら売り。b がまだ計算できない間は持たない。"""
    return np.where(np.isfinite(b), np.sign(a - b), 0)


def hold_until(buy, sell, leave_long=None, leave_short=None):
    """買い・売りのサインが出たら持ち、手じまいか反対のサインまで続ける。"""
    out, now = np.zeros(len(buy)), 0
    for i in range(len(buy)):
        if leave_long is not None and ((now > 0 and leave_long[i]) or (now < 0 and leave_short[i])):
            now = 0
        if buy[i]:
            now = 1
        elif sell[i]:
            now = -1
        out[i] = now
    return out


def rsi(close, n=14):
    d = np.diff(close, prepend=close[0])
    up, down = wilder(np.maximum(d, 0), n), wilder(np.maximum(-d, 0), n)
    return 100 * up / (up + down + 1e-12)


def parabolic(high, low, step=0.02, limit=0.2):
    out = np.zeros(len(high))
    rising, extreme, sar, af = True, high[0], low[0], step
    for i in range(1, len(high)):
        sar += af * (extreme - sar)
        j = max(i - 2, 0)
        if rising:
            sar = min(sar, low[i - 1], low[j])
            if low[i] < sar:
                rising, sar, extreme, af = False, extreme, low[i], step
            elif high[i] > extreme:
                extreme, af = high[i], min(af + step, limit)
        else:
            sar = max(sar, high[i - 1], high[j])
            if high[i] > sar:
                rising, sar, extreme, af = True, extreme, high[i], step
            elif low[i] < extreme:
                extreme, af = low[i], min(af + step, limit)
        out[i] = 1 if rising else -1
    return out


def stochastic(high, low, close, n=14, smooth=3):
    lo, hi = lowest(low, n), highest(high, n)
    k = sma(100 * (close - lo) / np.maximum(hi - lo, 1e-12), smooth)
    d = sma(k, smooth)
    k1, d1 = shift(k, 1), shift(d, 1)
    return hold_until((k1 < d1) & (k > d) & (k1 < 20), (k1 > d1) & (k < d) & (k1 > 80))


def ichimoku(high, low, close):
    tenkan = (highest(high, 9) + lowest(low, 9)) / 2
    kijun = (highest(high, 26) + lowest(low, 26)) / 2
    span_a = shift((tenkan + kijun) / 2, 26)
    span_b = shift((highest(high, 52) + lowest(low, 52)) / 2, 26)
    top, bottom, past = np.maximum(span_a, span_b), np.minimum(span_a, span_b), shift(close, 26)
    up = (tenkan > kijun) & (close > top) & (close > past)
    down = (tenkan < kijun) & (close < bottom) & (close < past)
    return np.where(up, 1, np.where(down, -1, 0))


def dmi(high, low, close, n=14, level=25):
    prev = np.r_[close[0], close[:-1]]
    tr = wilder(np.maximum(high, prev) - np.minimum(low, prev), n)
    up, down = np.diff(high, prepend=high[0]), -np.diff(low, prepend=low[0])
    plus = wilder(np.where((up > down) & (up > 0), up, 0.0), n) / np.maximum(tr, 1e-12)
    minus = wilder(np.where((down > up) & (down > 0), down, 0.0), n) / np.maximum(tr, 1e-12)
    adx = wilder(100 * np.abs(plus - minus) / (plus + minus + 1e-12), n)
    return np.where(adx >= level, np.sign(plus - minus), 0)


def all_methods(high, low, close) -> dict[str, np.ndarray]:
    mid, sd = sma(close, 20), pd.Series(close).rolling(20).std(ddof=0).values
    upper, lower = mid + 2 * sd, mid - 2 * sd
    macd = ema(close, 12) - ema(close, 26)
    signal, r, ma200 = ema(macd, 9), rsi(close), sma(close, 200)
    hi20, lo20 = shift(highest(high, 20), 1), shift(lowest(low, 20), 1)
    hi10, lo10 = shift(highest(high, 10), 1), shift(lowest(low, 10), 1)
    both = np.where((close > ma200) & (macd > signal), 1, np.where((close < ma200) & (macd < signal), -1, 0))
    return {
        "ゴールデンクロス 50/200": side_of(sma(close, 50), ma200),
        "ゴールデンクロス 25/75": side_of(sma(close, 25), sma(close, 75)),
        "短期クロス 5/20": side_of(sma(close, 5), mid),
        "MACD 12/26/9": np.sign(macd - signal),
        "RSI 30/70": hold_until(r < 30, r > 70),
        "ストキャスティクス 14/3/3": stochastic(high, low, close),
        "ボリンジャー逆張り 20/2σ": hold_until(close <= lower, close >= upper, close >= mid, close <= mid),
        "ボリンジャー順張り 20/2σ": hold_until(close >= upper, close <= lower, close <= mid, close >= mid),
        "一目均衡表 三役": ichimoku(high, low, close),
        "ブレイクアウト 20/10": hold_until(close > hi20, close < lo20, close < lo10, close > hi10),
        "パラボリック 0.02/0.2": parabolic(high, low),
        "DMI/ADX 14": dmi(high, low, close),
        "200本平均＋MACD": both,
    }
