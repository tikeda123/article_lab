"""v08: 主な数値の検算。engine.py と experiments.py を使わず、1日ずつたどる素朴な書き方で計算し直す。"""
from __future__ import annotations

from bisect import insort
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import common as c
from data import us_market


def forecast_and_sizing(s, start=1000):
    """start は、期間の比較（実験2）と、持つ量の調整（実験3）を始める行。"""
    r, idx, T = s.r.to_numpy(), s.r.index, len(s.r)
    per_year = s.ppy  # 毎日計算し直すと遅いので、1回だけ求める
    sq = pd.Series(r**2)
    lv = {k: np.log(np.sqrt(sq.rolling(k).mean().to_numpy())) for k in (5, 21, 63)}
    X = np.column_stack([np.ones(T), lv[5], lv[21], lv[63]])

    # 予測：21日ごとに、その日までに結果が出た標本だけで回帰をやり直す
    pred = np.full(T, np.nan)
    for t in range(1000, T, 21):
        known = np.arange(62, t - 20)  # 標本 i の結果は i+21 日目に確定する
        beta = np.linalg.lstsq(X[known], lv[21][known + 21], rcond=None)[0]
        for u in range(t, min(t + 21, T)):
            pred[u] = X[u] @ beta

    # 実験2
    P, M, R = [], [], []
    t = start
    while t + 21 < T:
        days = r[t + 1:t + 22]
        P.append(pred[t]); R.append(days.sum()); M.append(np.log(np.sqrt((days**2).mean())) - pred[t])
        t += 21

    # 実験3：1日ずつ、比率と費用をたどる
    held, order, pnl = 0.0, None, []  # order は翌日の終値で実行する注文
    goal = None
    for t in range(start, T):
        if t >= start + 2:
            pnl.append(held * r[t] - fee)
        fee = 0.0
        if order is not None:  # t 日の終値で売買し、費用は翌日の損益に入れる
            fee, held = 0.0005 * abs(order - held), order
        n_days = ((idx > idx[t] - pd.Timedelta(days=365)) & (idx <= idx[t])).sum() if t % 21 == 0 or t == start else None
        ppy = per_year[t]
        if n_days is not None:
            assert n_days == ppy, (idx[t], n_days, ppy)
        want = min(1.0, 0.15 / (np.exp(pred[t]) * np.sqrt(ppy)))
        if goal is None or abs(want - goal) > 0.10:
            goal = want
        order = goal
    pnl, base = np.array(pnl), r[start + 2:]
    ratio = pnl.std() / base.std()
    years = (idx[-1] - idx[start + 2]).days / 365.25
    diff = (pnl.sum() - ratio * base.sum()) / years
    return np.corrcoef(P, R)[0, 1], np.corrcoef(M, R)[0, 1], diff, ratio, (np.array(M), np.array(R), pnl, ratio * base, np.array(P))


def var_hits(s) -> int:
    r, T = s.r.to_numpy(), len(s.r)
    # 実験4：直近重視のVaRを1日ずつ
    var, z, hits = r[:1000].var(), [], 0  # z は小さい順に並べておく
    for t in range(1000, T):
        sd = var**0.5
        if len(z) >= 1000:
            pos = 0.01 * (len(z) - 1)  # 1%分位（隣り合う2つの値の間を直線でつなぐ）
            lo = int(pos)
            hits += r[t] / sd < z[lo] + (pos - lo) * (z[lo + 1] - z[lo])
        insort(z, r[t] / sd)
        var = 0.94 * var + 0.06 * r[t] ** 2
    return int(hits)


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex:
        f, g = ex.submit(forecast_and_sizing, us_market()), ex.submit(var_hits, us_market())
        (p_corr, m_corr, diff, ratio, _), hits = f.result(), g.result()
    d4, d5, d6 = (pd.read_csv(c.OUT / f"{f}.csv") for f in ("v04_decompose", "v05_sizing", "v06_var"))
    print("素朴な計算と、v04〜v06 の結果の差")
    out = [c.judge("予測できた分の相関", p_corr - d4["予測相関"][0], -1e-6, 1e-6, "+.1e"),
           c.judge("外れた分の相関", m_corr - d4["外れ相関"][0], -1e-6, 1e-6, "+.1e"),
           c.judge("固定保有との差（年率）", diff - d5["差（年率）"][0], -2e-6, 2e-6, "+.1e"),
           c.judge("固定保有の比率", ratio - d5["固定比率"][0], -1e-6, 1e-6, "+.1e"),
           c.judge("VaRの超過回数（直近重視）", hits - d6["超過"][2], 0, 0, "+.0f")]
    pd.DataFrame(out).to_csv(c.OUT / "v08_recalc.csv", index=False)
    raise SystemExit(0 if all(o["合格"] for o in out) else 1)
