"""v06: 実験4。直近の変動を使うと、想定外の損失が続く事態は減るか（翌日の99%VaR）。

倍率は両方式とも「その時点までの標準化リターンの1%分位」。違いをボラティリティの測り方だけに絞る。
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2, norm

import common as c
from data import sp500, us_market

WARM = 1000  # 標準化リターンをこの日数ためてから、分位を使い始める


def sigma_window(r: np.ndarray) -> np.ndarray:
    return pd.Series(r).rolling(1000).std().shift(1).values


def sigma_ewma(r: np.ndarray, lam=0.94) -> np.ndarray:
    out, v = np.full(len(r), np.nan), r[:1000].var()
    for t in range(1000, len(r)):
        out[t] = v ** 0.5
        v = lam * v + (1 - lam) * r[t] ** 2
    return out


def ll(k: int, n: int, p: float) -> float:
    return (k * np.log(p) if k else 0.0) + ((n - k) * np.log(1 - p) if n > k else 0.0)


def evaluate(hit: pd.Series) -> dict:
    h, n, k = hit.values, len(hit), int(hit.sum())
    kup = 2 * (ll(k, n, k / n) - ll(k, n, 0.01))
    a, b = h[:-1], h[1:]
    n0, n1, k0, k1 = (~a).sum(), a.sum(), (b & ~a).sum(), (b & a).sum()
    ind = 2 * (ll(k0, n0, k0 / n0) + ll(k1, n1, k1 / n1) - ll(k0 + k1, n0 + n1, (k0 + k1) / (n0 + n1)))
    return {"日数": n, "超過": k, "超過の割合": k / n, "Kupiec p": chi2.sf(kup, 1), "超過の翌日も超過": k1 / n1, "Christoffersen p": chi2.sf(ind, 1),
            "21日間の最大": int(hit.rolling(21).sum().max()), "年間の最大": int(hit.groupby(hit.index.year).sum().max())}


rows, keep = [], {}
for s in (us_market(), sp500()):
    r = s.r.values
    for name, sig in (("従来（1,000日の標準偏差）", sigma_window(r)), ("直近重視（1日ごとに0.94倍）", sigma_ewma(r))):
        z = pd.Series(r / sig)
        for mult, q in (("過去の1%分位", -z.expanding(WARM).quantile(0.01).shift(1).values), ("正規分布の2.33（参考）", np.full(len(r), norm.ppf(0.99)))):
            hit = pd.Series(z.values < -q, s.r.index)[1000 + WARM:]
            rows.append({"市場": s.name, "開始": hit.index[0].date(), "方式": name, "倍率": mult, **evaluate(hit)})
            if s.key == "us" and mult == "過去の1%分位":
                keep[name] = hit
t = pd.DataFrame(rows)
t.to_csv(c.OUT / "v06_var.csv", index=False)
print(t.drop(columns="日数").to_string(index=False, formatters={"超過の割合": "{:.2%}".format, "超過の翌日も超過": "{:.1%}".format, "Kupiec p": "{:.3f}".format, "Christoffersen p": "{:.1e}".format}))

fig, axes = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, sharey=True, gridspec_kw={"hspace": 0.32})
for ax, (name, hit) in zip(axes, keep.items()):
    n = hit.rolling(21).sum()
    ax.fill_between(n.index, n, step="post", color=c.C_BLUE, lw=0.6, edgecolor=c.C_BLUE)
    ax.set_title(f"{name}：最大 {int(n.max())}回")
    ax.grid(True, axis="y")
    ax.yaxis.set_major_locator(plt.MultipleLocator(4))
    ax.set(xlim=(n.index[0], n.index[-1]), ylim=(0, None))
fig.supylabel("直近21日間に、99%VaRを超えた回数", fontsize=10, color=c.C_GRAY, x=0.06)
fig.text(0.01, -0.02, "米国株（市場全体）。超過は、想定では平均して100日に1回。データ：Kenneth R. French Data Library", color=c.C_GRAY, fontsize=8.5)
c.save(fig, "v06_var.png")
