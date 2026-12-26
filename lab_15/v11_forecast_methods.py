"""v11: 値動きの大きさの予測は、難しい方法でないとだめか。設定と仮説は DESIGN_usage.ja.md。"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import common as c
from data import others, sp500, us_market
from engine import har_forecast, period_starts, period_sums, rolling_vol
from experiments import sizing

BASE = "その日までの全期間の平均"
SIMPLE, MAIN = "直近21日の実績", "回帰（これまでの主な方法）"
MIX = "追加：直近21日と全期間の平均の中間"  # v12の結果を見た後に加えた。仮説の判定には使わない
LIMIT = 0.10  # 仮説：減った割合の差（中央値）がこれより小さい


def ewma(r: np.ndarray, lam: float = 0.94) -> np.ndarray:
    out, v = np.empty(len(r)), (r[:21] ** 2).mean()
    for t, x in enumerate(r):
        v = lam * v + (1 - lam) * x * x
        out[t] = v**0.5
    return out


def methods(s) -> dict:
    r = s.x
    f = {f"直近{k}日の実績": np.log(rolling_vol(r, k)[:, 0]) for k in (5, 21, 63, 252)}
    f["直近ほど重くする平均（0.94）"] = np.log(ewma(r[:, 0]))
    f[MAIN] = har_forecast(r, s.init)[:, 0]
    f[BASE] = 0.5 * np.log(np.cumsum(r[:, 0] ** 2) / np.arange(1, len(r) + 1))
    f[MIX] = np.log((np.exp(f[SIMPLE]) + np.exp(f[BASE])) / 2)
    return f


def one(s) -> dict:
    r, f = s.x, methods(s)
    cut = {k: [] for k in f if k != BASE}
    for off in range(c.H):
        st = period_starts(len(r), s.init, off)
        y = period_sums(r, st)[1][:, 0]
        mse = {k: ((y - v[st]) ** 2).mean() for k, v in f.items()}
        for k in cut:
            cut[k].append(1 - mse[k] / mse[BASE])
    return {k: (v[0], min(v), max(v)) for k, v in cut.items()}


if __name__ == "__main__":
    series = [us_market(), sp500(), *others()]
    with ProcessPoolExecutor(c.WORKERS) as ex:
        res = dict(zip([s.name for s in series], ex.map(one, series)))
    t = pd.DataFrame({m: {k: v[0] for k, v in d.items()} for m, d in res.items()}).T
    t.loc["中央値"] = t.median()
    t.to_csv(c.OUT / "v11_forecast_methods.csv", index_label="市場")
    print("予測の誤差が、全期間の平均を使う場合よりどれだけ減ったか（対数の誤差の二乗平均、1なら誤差なし）")
    print(t.T.to_string(float_format=lambda v: f"{v:+.2f}"))
    gap = t.drop("中央値")[MAIN] - t.drop("中央値")[SIMPLE]
    wins = {b: int((t.drop("中央値")[MIX] > t.drop("中央値")[b]).sum()) for b in (SIMPLE, "直近ほど重くする平均（0.94）", MAIN)}
    print("\n追加分析：中間の予測が上回った系列の数（8系列中） " + "、".join(f"{k} に対して {v}" for k, v in wins.items()))
    us = us_market()
    rows = []
    print("\n持つ量の調整（米国株、v05と同じ設定）で、予測の方法だけを変える")
    for k, v in methods(us).items():
        e = sizing(us, v[:, None], ci=False)
        rows.append({"方法": k, "差（年率）": e["差"], "最大÷最小 調整": e["最大÷最小 調整"], "最大÷最小 固定": e["最大÷最小 固定"], "年間売買": e["年間売買"], "1年ボラ 下": e["1年ボラ 調整"][0], "1年ボラ 上": e["1年ボラ 調整"][1]})
        print(f"  {k}： 1年ボラの最大÷最小 {e['最大÷最小 調整']:.1f}（固定保有 {e['最大÷最小 固定']:.1f}）、差 {e['差']:+.2%}、売買 {e['年間売買']:.1f}倍/年")
    pd.DataFrame(rows).to_csv(c.OUT / "v11_sizing_by_method.csv", index=False)
    print("\n回帰と直近21日の実績の差（開始日21通りの範囲）")
    for m, d in res.items():
        print(f"  {m}： 回帰 {d[MAIN][0]:+.2f}（{d[MAIN][1]:+.2f}〜{d[MAIN][2]:+.2f}）、直近21日 {d[SIMPLE][0]:+.2f}（{d[SIMPLE][1]:+.2f}〜{d[SIMPLE][2]:+.2f}）")
    print(f"\n差の中央値 {gap.median():+.3f} → 仮説（{LIMIT:.2f}未満）は{'支持' if gap.median() < LIMIT else '不支持'}")
