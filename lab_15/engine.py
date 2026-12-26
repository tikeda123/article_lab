"""計算エンジン。配列はすべて「日 × 市場」の2次元。実データは市場1本として渡す。

ボラティリティは日次リターンの二乗平均の平方根（平均は引かない）。符号を反転しても値が変わらない。
"""
from __future__ import annotations

import numpy as np

from common import BAND, BLOCK, CAP, COST, H, HAR_WINDOWS, N_BOOT, TARGET_VOL, YEAR_ROWS


# ---------------------------------------------------------------- ボラティリティと予測
def rolling_vol(r: np.ndarray, k: int) -> np.ndarray:
    """その日を最後とする k 日間の、1日あたりのボラティリティ。"""
    c = np.vstack([np.zeros((1, r.shape[1])), np.cumsum(r**2, axis=0)])
    out = np.full(r.shape, np.nan)
    out[k - 1:] = np.sqrt(np.maximum(c[k:] - c[:-k], 1e-14) / k)
    return out


def har_forecast(r: np.ndarray, init: int) -> np.ndarray:
    """各日の終値時点で予測した、次の21日間の対数ボラティリティ（1日あたり）。

    結果が確定した標本（その日までに21日間が終わったもの）だけで、21日ごとに回帰をやり直す。
    """
    T, S = r.shape
    x = np.stack([np.ones_like(r)] + [np.log(rolling_vol(r, k)) for k in HAR_WINDOWS], axis=-1)
    y = np.full(r.shape, np.nan)
    y[:-H] = np.log(rolling_vol(r, H))[H:]
    pred = np.full(r.shape, np.nan)
    k = x.shape[-1]
    A, b, done = np.zeros((S, k, k)), np.zeros((S, k)), max(HAR_WINDOWS) - 1
    for t in range(init, T, H):
        xs, ys = x[done:t - H + 1], y[done:t - H + 1]
        A += np.einsum("tsi,tsj->sij", xs, xs)
        b += np.einsum("tsi,ts->si", xs, ys)
        done = t - H + 1
        beta = np.linalg.solve(A, b[..., None])[..., 0]
        pred[t:t + H] = np.einsum("tsi,si->ts", x[t:t + H], beta)
    return pred


# ---------------------------------------------------------------- 期間ごとの集計
def period_starts(T: int, first: int, offset: int = 0) -> np.ndarray:
    """各期間の直前の日。first 日目の終値で予測し、翌日からの21日間を1期間とする。"""
    return np.arange(first + offset, T - H, H)


def period_sums(r: np.ndarray, starts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """期間のリターン（日次の合計）と、期間の対数ボラティリティ（1日あたり）。"""
    c = np.vstack([np.zeros((1, r.shape[1])), np.cumsum(r, axis=0)])
    q = np.vstack([np.zeros((1, r.shape[1])), np.cumsum(r**2, axis=0)])
    ret = c[starts + H + 1] - c[starts + 1]
    return ret, 0.5 * np.log((q[starts + H + 1] - q[starts + 1]) / H)


def corr(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a, b = a - a.mean(axis=0), b - b.mean(axis=0)
    return (a * b).sum(axis=0) / np.sqrt((a**2).sum(axis=0) * (b**2).sum(axis=0))


def flipped_returns(r: np.ndarray, starts: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """日次リターンの上げ下げだけをランダムに入れ替えた、期間リターン（期間 × n 通り）。r は1市場。"""
    blk = r[starts[:, None] + 1 + np.arange(H), 0]
    out = []
    for i in range(0, n, 250):
        sign = rng.integers(0, 2, (len(starts), H, min(250, n - i)), dtype=np.int8) * 2.0 - 1.0
        out.append(np.einsum("ph,phb->pb", blk, sign))
    return np.concatenate(out, axis=1)


# ---------------------------------------------------------------- 保有量の調整
def positions(logvol: np.ndarray, ppy: np.ndarray, first: int, *, cap=CAP, band=BAND, every=1) -> np.ndarray:
    """w[t] は t 日のリターンにかかる比率。t 日の終値で計算し、t+1 日の終値で売買し、t+2 日から効く。

    売買の間は比率を一定とみなす（値動きによる比率のずれは無視する）。
    """
    target = np.minimum(cap, TARGET_VOL / (np.exp(logvol) * np.sqrt(ppy)[:, None]))
    w, cur = np.zeros_like(logvol), target[first].copy()
    for t in range(first, len(logvol) - 2):
        if (t - first) % every == 0:
            cur = np.where(np.abs(target[t] - cur) > band, target[t], cur)
        w[t + 2] = cur
    return w


def managed(r: np.ndarray, w: np.ndarray, first: int, cost=COST) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """調整した運用と、同じボラティリティにそろえた固定保有の日次リターン。最初の建玉の費用も引く。"""
    s = (w * r - cost * np.abs(np.diff(w, axis=0, prepend=np.zeros((1, w.shape[1])))))[first + 2:]
    base = r[first + 2:]
    ratio = s.std(axis=0) / base.std(axis=0)
    return s, ratio * base, ratio


def edge(s: np.ndarray, fixed: np.ndarray, ppy: float) -> np.ndarray:
    return ppy * (s - fixed).mean(axis=0)


def edge_interval(s: np.ndarray, base: np.ndarray, ppy: float, rng: np.random.Generator, n=N_BOOT, block=BLOCK):
    """差の95%区間（1市場）。ブロックを引き直すたびに、固定保有の比率も計算し直す。"""
    k = len(s) // block
    f = lambda z: z[: k * block].reshape(k, block).sum(axis=1)
    q = np.stack([f(s), f(base), f(s**2), f(base**2)], axis=1)
    m = np.stack([q[rng.integers(0, k, k)].sum(axis=0) for _ in range(n)]) / (k * block)
    ratio = np.sqrt((m[:, 2] - m[:, 0] ** 2) / (m[:, 3] - m[:, 1] ** 2))
    return np.quantile(ppy * (m[:, 0] - ratio * m[:, 1]), [0.025, 0.975])


# ---------------------------------------------------------------- リスク量
def year_vol(z: np.ndarray, ppy) -> np.ndarray:
    """252行ごとの年率ボラティリティの推移。ppy は1つの値か、z と同じ長さの配列。"""
    return (rolling_vol(z, YEAR_ROWS) * np.sqrt(np.broadcast_to(ppy, len(z)))[:, None])[YEAR_ROWS - 1:]


def worst_days(z: np.ndarray, q=0.01) -> np.ndarray:
    return np.sort(z, axis=0)[: max(1, int(q * len(z)))].mean(axis=0)


def max_drawdown(z: np.ndarray) -> np.ndarray:
    v = np.vstack([np.ones((1, z.shape[1])), np.cumprod(1 + z, axis=0)])
    return (v / np.maximum.accumulate(v, axis=0) - 1).min(axis=0)
