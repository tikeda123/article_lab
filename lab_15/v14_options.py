"""v14: 市場の予想（VIX）と比べる。予測できた分は、すでに価格に入っているか。設定は DESIGN_usage.ja.md。

VIXの値で売買できたとみなした「めやす」で、実際のオプションの損益ではない。費用も引いていない。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import common as c
from data import sp500_price, vix
from engine import har_forecast, period_sums

s = sp500_price()
r, idx = s.x, s.r.index
f = har_forecast(r, s.init)[:, 0] + 0.5 * np.log(252)
v = np.log(vix().reindex(idx, method="ffill").to_numpy())
first = int(idx.searchsorted(pd.Timestamp("1990-01-02")))


def r2(y, *x) -> float:
    a = np.column_stack([np.ones(len(y)), *x])
    e = y - a @ np.linalg.lstsq(a, y, rcond=None)[0]
    return 1 - (e @ e) / ((y - y.mean()) ** 2).sum()


def one(off: int) -> dict:
    st = np.arange(first + off, len(r) - c.H, c.H)
    y = period_sums(r, st)[1][:, 0] + 0.5 * np.log(252)
    V, R = np.exp(v[st]), np.exp(y)
    buy = 100 * (R**2 - V**2) / (2 * V)  # ポイント（年率%）
    k = lambda a, b: np.corrcoef(a, b)[0, 1]
    g = f[st] - v[st]
    hi = g > np.median(g)
    t = (buy[hi].mean() - buy[~hi].mean()) / np.sqrt(buy[hi].var(ddof=1) / hi.sum() + buy[~hi].var(ddof=1) / (~hi).sum())
    return {"期間数": len(st), "R2 予測": r2(y, f[st]), "R2 VIX": r2(y, v[st]), "R2 両方": r2(y, f[st], v[st]), "VIXの平均": 100 * V.mean(), "実際の平均": 100 * R.mean(),
            "買い手と予測できた分": k(buy, f[st]), "買い手と外れた分": k(buy, y - f[st]), "売り手が勝った割合": (buy < 0).mean(), "売り手の平均": -buy.mean(),
            "売り手の最悪": -buy.max(), "最悪は平均の何か月分": buy.max() / -buy.mean(), "予測とVIXの差で選ぶ効果のt": t, "最悪の期間の開始": idx[st[buy.argmax()] + 1].date()}


t = pd.DataFrame([one(k) for k in range(c.H)])
t.insert(0, "開始日のずれ", range(c.H))
t.to_csv(c.OUT / "v14_options.csv", index=False)
print(f"S&P 500（価格のみ）とVIX、{idx[first].year}〜{idx[-1].year}年")
for k in t.columns[1:-1]:
    print(f"  {k}： {t[k][0]:.2f}（開始日21通り {t[k].min():.2f}〜{t[k].max():.2f}）")
print(f"  最悪の期間の開始： {t['最悪の期間の開始'][0]}")
