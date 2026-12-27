"""v13: 市場ごとにリスクをそろえる。同じ金額ずつ持つ場合と比べる。設定と仮説は DESIGN_usage.ja.md。"""
from __future__ import annotations

import numpy as np
import pandas as pd

import common as c
from data import others

CUT = 0.20  # 仮説：最も大きい市場の割合が、20ポイント以上小さくなる
M = {s.key: s for s in others()}


def table(keys) -> pd.DataFrame:
    """すべての市場の取引日がそろう日だけで作ったリターン。間の日の動きは次の日に含める。"""
    level = pd.concat([(1 + M[k].r).cumprod().rename(M[k].name) for k in keys], axis=1, join="inner")
    return level.pct_change().dropna()


def erc(cov: np.ndarray) -> np.ndarray:
    """相関も使って、各市場のリスクの寄与を等しくする比率（1市場ずつ解く繰り返し計算）。"""
    n, v = len(cov), np.diag(cov)
    w = 1 / np.sqrt(v)
    for _ in range(200):
        for i in range(n):
            a = cov[i] @ w - v[i] * w[i]
            w[i] = (-a + np.sqrt(a * a + 4 * v[i])) / (2 * v[i])
    part = w * (cov @ w)
    assert np.ptp(part) < 1e-6 * part.mean(), "リスクの寄与がそろっていない"
    return w / w.sum()


def run(keys, k: int = 63, how: str = "逆数") -> dict:
    r = table(keys)
    x, n = r.to_numpy(), r.shape[1]
    first = 252  # どの日数でも同じ期間で比べる
    out = {}
    for name in ("同じ金額", how):
        w, pnl, part, hist = np.full(n, 1 / n), [], [], []
        new = w
        for t in range(first, len(x)):
            if t > first + 1:  # t 日の損益。比率は、値動きによるずれも反映する
                part.append(w * x[t])
                w = w * (1 + x[t]) / (1 + w @ x[t])
            if t > first and (t - first - 1) % c.H == 0:  # 前の日に計算した比率を、この日の終値で実行
                w = new
            hist.append(w)
            if (t - first) % c.H == 0:
                z = x[t - k + 1:t + 1]
                new = np.full(n, 1 / n) if name == "同じ金額" else erc(z.T @ z / k) if how == "相関も使う" else (lambda q: q / q.sum())(1 / np.sqrt((z**2).mean(axis=0)))
        part = np.array(part)
        pnl = part.sum(axis=1)
        share = np.array([np.cov(part[:, i], pnl)[0, 1] for i in range(n)]) / pnl.var(ddof=1)
        money = np.cumprod(1 + pnl)
        out[name] = {"割合": dict(zip(r.columns, share)), "平均比率": dict(zip(r.columns, np.mean(hist, axis=0))), "最大の割合": share.max(),
                     "年率ボラ": pnl.std() * 252**0.5, "年率平均": pnl.mean() * 252, "最悪1%の日": np.sort(pnl)[: int(0.01 * len(pnl))].mean(),
                     "MaxDD": (money / np.maximum.accumulate(np.maximum(money, 1)) - 1).min(), "期間": (r.index[first + 2].date(), r.index[-1].date(), len(pnl))}
    return out


if __name__ == "__main__":
    three, five = ("qqq", "usdjpy", "btc"), ("qqq", "dax", "usdjpy", "eurusd", "btc")
    cases = [("主：3市場、直近63日", three, 63, "逆数"), ("3市場、直近21日", three, 21, "逆数"), ("3市場、直近252日", three, 252, "逆数"),
             ("3市場、相関も使う", three, 63, "相関も使う"), ("5市場、直近63日", five, 63, "逆数"), ("5市場、相関も使う", five, 63, "相関も使う")]
    rows = []
    for label, keys, k, how in cases:
        e = run(keys, k, how)
        for name, d in e.items():
            rows += [{"設定": label, "持ち方": "同じ金額" if name == "同じ金額" else "予測に合わせる", "市場": m, "リスクの割合": v, "平均比率": d["平均比率"][m],
                      "全体の年率ボラ": d["年率ボラ"], "全体の年率平均": d["年率平均"], "最悪1%の日": d["最悪1%の日"], "MaxDD": d["MaxDD"], "開始": d["期間"][0], "終了": d["期間"][1], "日数": d["期間"][2]} for m, v in d["割合"].items()]
    t = pd.DataFrame(rows)
    t.to_csv(c.OUT / "v13_equal_risk.csv", index=False)
    for (label, how), g in t.groupby(["設定", "持ち方"], sort=False):
        print(f"{label}・{how}（{g['開始'].iloc[0]}〜{g['終了'].iloc[0]}、{g['日数'].iloc[0]}日）")
        print("   リスクの割合 " + "、".join(f"{m} {v:.0%}" for m, v in zip(g["市場"], g["リスクの割合"])) + "  ／ 平均比率 " + "、".join(f"{m} {v:.0%}" for m, v in zip(g["市場"], g["平均比率"]))
              + f"  ／ 年率ボラ {g['全体の年率ボラ'].iloc[0]:.1%}、年率平均 {g['全体の年率平均'].iloc[0]:+.1%}、最悪1%の日 {g['最悪1%の日'].iloc[0]:.1%}、MaxDD {g['MaxDD'].iloc[0]:.0%}")
    a, b = (t[(t["設定"] == cases[0][0]) & (t["持ち方"] == h)]["リスクの割合"].max() for h in ("同じ金額", "予測に合わせる"))
    print(f"\n最も大きい市場の割合 {a:.0%} → {b:.0%}。仮説（{CUT:.0%}以上小さい）は{'支持' if a - b >= CUT else '不支持'}")
