"""実験1〜3の計算。米国株（v03〜v05）と他市場（v07）で、同じ関数を使う。"""
from __future__ import annotations

import numpy as np

import common as c
from data import Series
from engine import (corr, edge, edge_interval, flipped_returns, har_forecast, managed, max_drawdown, period_starts,
                    period_sums, positions, rolling_vol, worst_days, year_vol)

POWER80 = 1.96 + 0.84  # 80%の確率で検出できる大きさ = これ × 偶然の範囲の標準偏差


def _range(x: np.ndarray) -> tuple[float, float]:
    return tuple(np.quantile(x, [0.025, 0.975]))


def _lag(x: np.ndarray) -> np.ndarray:
    return corr(x[:-1], x[1:])


def persistence(s: Series, n: int = c.N_FLIP) -> dict:
    """実験1：隣り合う21営業日の、リターンどうし・ボラティリティどうしの相関。"""
    rng, r = np.random.default_rng([c.SEED, 1]), s.x
    st = np.arange(-1, len(r) - c.H, c.H)
    ret, lv = period_sums(r, st)
    offs = np.array([[_lag(v)[0] for v in period_sums(r, np.arange(-1 + k, len(r) - c.H, c.H))] for k in range(c.H)])
    null_r = _lag(flipped_returns(r, st, n, rng))
    sq, null_v = r[: len(st) * c.H, 0] ** 2, []
    for _ in range(0, n, 100):  # 日付の並べ替え：変動の大きさの分布は同じで、続く性質だけが消える
        p = rng.permuted(np.broadcast_to(sq, (100, len(sq))), axis=1).reshape(100, len(st), c.H).sum(axis=2)
        null_v.append(_lag(0.5 * np.log(p.T)))
    null_v = np.concatenate(null_v)
    return {"ret": ret[:, 0], "vol": np.exp(lv[:, 0]) * np.sqrt(s.ppy[st + c.H]), "期間数": len(st),
            "リターン相関": _lag(ret)[0], "リターン範囲": _range(null_r), "リターン開始日": (offs[:, 0].min(), offs[:, 0].max()),
            "ボラ相関": _lag(lv)[0], "ボラ範囲": _range(null_v), "ボラ開始日": (offs[:, 1].min(), offs[:, 1].max())}


def decompose(s: Series, n: int = c.N_FLIP, first: int | None = None) -> dict:
    """実験2：予測できた分・外れた分と、同じ期間のリターンの関係。first は最初の期間の直前の日。"""
    first = s.init if first is None else first
    rng, r = np.random.default_rng([c.SEED, 2]), s.x
    f = har_forecast(r, s.init)

    def parts(k):
        st = period_starts(len(r), first, k)
        ret, lv = period_sums(r, st)
        return st, ret, f[st], lv - f[st], lv

    st, ret, pred, miss, lv = parts(0)
    offs = np.array([[corr(p, q)[0], corr(m, q)[0]] for _, q, p, m, _ in map(parts, range(c.H))])
    flips = flipped_returns(r, st, n, rng)
    out = {"期間数": len(st), "予測と実際の相関": corr(pred, lv)[0], "開始": s.r.index[st[0] + 1].date(),
           "periods": (s.r.index[st + 1], pred[:, 0], miss[:, 0], ret[:, 0])}
    for i, (name, x) in enumerate((("予測", pred), ("外れ", miss))):
        null, obs = corr(x, flips), corr(x, ret)[0]
        g = np.searchsorted(np.quantile(x, [1 / 3, 2 / 3]), x[:, 0])
        m = [ret[g == k, 0] for k in range(3)]
        out |= {name + "相関": obs, name + "範囲": _range(null), name + "開始日": (offs[:, i].min(), offs[:, i].max()),
                name + "公式の誤判定": (np.abs(null) * np.sqrt((len(st) - 2) / (1 - null**2)) > 1.96).mean(),  # 上げ下げはランダムなので、本来は約5%
                name + "p負側": (1 + (null <= obs).sum()) / (n + 1), name + "検出できる相関": POWER80 * null.std(),
                name + "3群": [(v.mean(), 1.96 * v.std(ddof=1) / np.sqrt(len(v))) for v in m]}
    out["判定"] = "支持" if out["外れ相関"] < out["外れ範囲"][0] else "判定できない"
    return out


def sizing(s: Series, logvol: np.ndarray | None = None, *, first: int | None = None, ppy=None, cost=c.COST,
           ci: bool = True, **rule) -> dict:
    """実験3：予測に応じて比率を変えた運用と、同じボラティリティの固定保有。"""
    r, first = s.x, s.init if first is None else first
    f = har_forecast(r, s.init) if logvol is None else logvol
    w = positions(f, s.ppy if ppy is None else ppy, first, **rule)
    a = first + 2
    z, fixed, ratio = managed(r, w, first, cost)
    days = s.r.index[a:]
    py = len(days) / ((days[-1] - days[0]).days / 365.25)
    yz, yf = year_vol(z, s.ppy[a:]), year_vol(fixed, s.ppy[a:])
    rz, rf = yz.max() / yz.min(), yf.max() / yf.min()
    out = {"開始": days[0].date(), "終了": days[-1].date(), "年数": len(days) / py, "差": edge(z, fixed, py)[0],
           "固定比率": ratio[0], "シャープ 調整": z.mean() / z.std() * py**0.5, "シャープ 固定": fixed.mean() / fixed.std() * py**0.5,
           "年率ボラ": z.std() * py**0.5, "1年ボラ 調整": (yz.min(), yz.max()), "1年ボラ 固定": (yf.min(), yf.max()),
           "最大÷最小 調整": rz, "最大÷最小 固定": rf, "比の縮小": 1 - rz / rf, "最悪1% 調整": worst_days(z)[0], "最悪1% 固定": worst_days(fixed)[0],
           "最大下落 調整": max_drawdown(z)[0], "最大下落 固定": max_drawdown(fixed)[0], "平均比率": w[a:].mean(),
           "90%以上の日": (w[a:] >= 0.9).mean(), "年間売買": np.abs(np.diff(w[a:, 0])).sum() / (len(days) / py),
           "path": (days[c.YEAR_ROWS - 1:], yz[:, 0], yf[:, 0])}
    if ci:
        out["区間"] = tuple(edge_interval(z[:, 0], r[a:, 0], py, np.random.default_rng([c.SEED, 3])))
        out["検出できる差"] = POWER80 * (out["区間"][1] - out["区間"][0]) / 3.92
    out["3b"] = bool(out["比の縮小"] >= c.RISK_CUT and out["最悪1% 調整"] > out["最悪1% 固定"])
    return out


def past_vol(s: Series, k: int) -> np.ndarray:
    return np.log(rolling_vol(s.x, k))


def future_vol(s: Series) -> np.ndarray:
    """その日の翌日からの21日間の実際のボラティリティ。現実には使えない（上限の参考）。"""
    f = np.full(s.x.shape, np.nan)
    f[:-c.H] = np.log(rolling_vol(s.x, c.H))[c.H:]
    return f


def pair(v, fmt="+.2f") -> str:
    return f"{v[0]:{fmt}}〜{v[1]:{fmt}}"
