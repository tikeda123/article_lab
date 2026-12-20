"""売買の計算：足を作る → 持ち高を1時間足に移す → 費用込みの損益 → 集計。"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common import DAYS_PER_YEAR, FIRST_TRADE_HOUR, PAIRS, SPLIT, TIMEFRAMES, Market, load_market
from methods import all_methods


def make_bars(m: Market, tf: str):
    """tf の足と、その足が確定した後に最初に売買できる1時間足の番号を返す。"""
    hour = m.index.hour.values
    key = {"1h": np.arange(len(m)), "4h": m.day * 10 + hour // 4, "1d": m.day}[tf]
    start = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    end = np.r_[start[1:], len(m)] - 1
    high, low = np.maximum.reduceat(m.high, start), np.minimum.reduceat(m.low, start)
    trade_at = end + 1
    hour_ext = np.r_[hour, FIRST_TRADE_HOUR]
    while (wait := (trade_at < len(m)) & (hour_ext[np.minimum(trade_at, len(m))] < FIRST_TRADE_HOUR)).any():
        trade_at = trade_at + wait
    return high, low, m.close[end], trade_at


def to_hourly(m: Market, position: np.ndarray, trade_at: np.ndarray) -> np.ndarray:
    """足ごとの持ち高を、1時間足の始値から持つ形に直す。"""
    ok = trade_at < len(m)
    last = pd.Series(position[ok], trade_at[ok]).groupby(level=0).last()
    return last.reindex(range(len(m))).ffill().fillna(0).values


def hourly_pnl(m: Market, w: np.ndarray, with_cost: bool = True, with_swap: bool = True) -> np.ndarray:
    """始値から次の始値までの損益（比率、借入なし）。"""
    next_open = np.r_[m.open[1:], m.close[-1]]
    pnl = w * (next_open / m.open - 1)
    if with_swap:
        pnl = pnl + np.where(w > 0, m.swap_long, np.where(w < 0, m.swap_short, 0))
    if with_cost:
        pnl = pnl - np.abs(np.diff(w, prepend=0)) * m.half_cost / m.open
    return pnl


def trades_of(w: np.ndarray):
    """1回の売買の始まりと終わり（終わりは含まない）。"""
    begin = np.flatnonzero(np.diff(w, prepend=0) != 0)
    end = np.r_[begin[1:], len(w)]
    keep = w[begin] != 0
    return begin[keep], end[keep]


def to_daily(m: Market, pnl: np.ndarray) -> pd.Series:
    days, where = np.unique(m.day, return_inverse=True)
    return pd.Series(np.bincount(where, pnl), pd.Timestamp("2000-01-01") + pd.to_timedelta(days, "D"))


def t_stat(y: np.ndarray, lags: int = 20) -> float:
    """平均がゼロかどうかの t 値（Newey-West、20日分の相関を考慮）。"""
    e = y - y.mean()
    var = (e**2).sum() + 2 * sum((1 - k / (lags + 1)) * (e[k:] * e[:-k]).sum() for k in range(1, lags + 1))
    return float(y.sum() / var**0.5) if var > 0 else 0.0


def annual(y) -> float:
    return float(np.mean(y) * DAYS_PER_YEAR * 100)


def summarize(m: Market, w: np.ndarray) -> dict:
    net = hourly_pnl(m, w)
    daily = to_daily(m, net)
    first, second = daily[daily.index < SPLIT], daily[daily.index >= SPLIT]
    begin, end = trades_of(w)
    total = np.r_[0, np.cumsum(net)]
    trade = total[end] - total[begin]
    win, loss = trade[trade > 0].mean() * 100, -trade[trade <= 0].mean() * 100
    equity = np.r_[1, np.cumprod(1 + daily.values)]
    years = (daily.index[-1] - daily.index[0]).days / 365.25
    return {
        "trades": len(begin),
        "trades_per_year": len(begin) / years,
        "win_rate": (trade > 0).mean() * 100,
        "avg_win": win,
        "avg_loss": loss,
        "breakeven_win_rate": loss / (win + loss) * 100,
        "annual": annual(daily),
        "annual_2010_2017": annual(first),
        "annual_2018_2026": annual(second),
        "annual_before_spread": annual(to_daily(m, hourly_pnl(m, w, with_cost=False))),
        "annual_before_all": annual(to_daily(m, hourly_pnl(m, w, with_cost=False, with_swap=False))),
        "t": t_stat(daily.values),
        "max_drawdown": (equity / np.maximum.accumulate(equity) - 1).min() * 100,
        "final": equity[-1] * 100,
    }


def positions(m: Market):
    """手法 × 足ごとに、1時間足に直した持ち高を順に返す。"""
    for tf in TIMEFRAMES:
        high, low, close, trade_at = make_bars(m, tf)
        for name, pos in all_methods(high, low, close).items():
            yield name, tf, to_hourly(m, pos, trade_at)


def simulate(cost: float | None = None) -> pd.DataFrame:
    """13手法 × 3つの足 × 4市場 = 156通り。"""
    rows = []
    for pair in PAIRS:
        m = load_market(pair) if cost is None else load_market(pair, cost)
        rows += [{"method": n, "timeframe": tf, "pair": pair, **summarize(m, w)} for n, tf, w in positions(m)]
    return pd.DataFrame(rows)
