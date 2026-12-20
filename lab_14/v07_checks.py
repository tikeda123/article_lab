"""v07: 計算の検査。(1) 別の書き方で計算し直す、(2) 未来の情報を使っていないか、(3) 内訳の合計。"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from common import FIRST_TRADE_HOUR, PAIRS, check, load_market, require_data
from engine import hourly_pnl, make_bars, positions, to_hourly, trades_of
from methods import all_methods

require_data()
ok = True
m = load_market("USDJPY")
h = pd.Series(m.close, m.index)
hour = m.index.hour.values


def trade_by_trade(signal: np.ndarray, at: list[int]) -> tuple[float, int]:
    """売買を1回ずつ順にたどる、engine.py とは別の計算。"""
    total, side, entry, count = 0.0, 0, None, 0
    opens = np.r_[m.open, m.close[-1]]

    def close_trade(a, b, pay_exit):
        gain = side * sum(opens[k + 1] / opens[k] - 1 for k in range(a, b))
        swap = (m.swap_long if side > 0 else m.swap_short)[a:b].sum()
        return gain + swap - m.half_cost / m.open[a] - (m.half_cost / m.open[b] if pay_exit else 0)

    for i, j in enumerate(at):
        if j >= len(m) or (i + 1 < len(at) and at[i + 1] == j) or signal[i] == side:
            continue
        if side != 0:
            total, count = total + close_trade(entry, j, True), count + 1
        side, entry = signal[i], j
    if side != 0:
        total, count = total + close_trade(entry, len(m), False), count + 1
    return total * 100, count


def wait(i: int) -> int:
    while i < len(m) and hour[i] < FIRST_TRADE_HOUR:
        i += 1
    return i


print("(1) 別の書き方での再計算（USDJPY、損益の合計 % と売買回数）")
w = {(n, tf): x for n, tf, x in positions(m)}
day = h.groupby(h.index.normalize()).last()
a, b = day.rolling(50).mean(), day.rolling(200).mean()
gc = np.where(b.notna(), np.sign(a - b), 0)
gc_at = [wait(int(np.searchsorted(m.index, x + pd.Timedelta(days=1)))) for x in day.index]
macd = h.ewm(span=12, adjust=False).mean() - h.ewm(span=26, adjust=False).mean()
mac = np.sign(macd - macd.ewm(span=9, adjust=False).mean()).values
mac_at = [wait(i + 1) for i in range(len(m))]
for label, key, sig, at in (("ゴールデンクロス 50/200 日足", ("ゴールデンクロス 50/200", "1d"), gc, gc_at), ("MACD 1時間足", ("MACD 12/26/9", "1h"), mac, mac_at)):
    total, count = trade_by_trade(sig, at)
    ok &= check(label + " 損益", total, hourly_pnl(m, w[key]).sum() * 100, 0.01)
    ok &= check(label + " 回数", count, len(trades_of(w[key])[0]), 0)

print("\n(2) 未来を使っていないか：データを途中で切っても、それまでのサインが変わらないこと")
for pair in PAIRS:
    q, bad = load_market(pair), 0
    for tf in ("1h", "4h", "1d"):
        high, low, close, _ = make_bars(q, tf)
        full = all_methods(high, low, close)
        for cut in (int(len(close) * x) for x in (0.3, 0.6, 0.9)):
            part = all_methods(high[:cut], low[:cut], close[:cut])
            bad += sum(not np.array_equal(full[n][:cut], part[n]) for n in full)
    ok &= check(f"{pair} で変わった数（117回の比較）", 0, bad, 0)

print("\n(3) 費用込みの損益 = 費用前の損益 - 売買した量 × 片道の費用")
worst = max(abs(hourly_pnl(m, x).sum() - hourly_pnl(m, x, False).sum() + (np.abs(np.diff(x, prepend=0)) * m.half_cost / m.open).sum()) for x in w.values())
ok &= check("最大の差", 0, worst, 1e-9)
ok &= check("0〜1時台に持ち高を変えた回数", 0, sum(int((np.diff(x, prepend=0) != 0)[hour < FIRST_TRADE_HOUR].sum()) for x in w.values()), 0)
sys.exit(0 if ok else 1)
