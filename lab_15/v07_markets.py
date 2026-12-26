"""v07: 他市場。実験1〜3を同じ設定で行い、「判定できない」市場を区別する。

期間が重なる市場（とくに株価指数どうし）は同じ出来事で動くので、独立した証拠として数えない。
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import pandas as pd

import common as c
from data import others, sp500, us_market
from experiments import decompose, pair, persistence, sizing


def one(s):
    a, b, e = persistence(s), decompose(s), sizing(s)
    ok1 = a["ボラ相関"] > a["ボラ範囲"][1] and a["リターン範囲"][0] <= a["リターン相関"] <= a["リターン範囲"][1]
    return {"市場": s.name, "期間": f"{s.r.index[0].year}〜{s.r.index[-1].year}", "期間数": b["期間数"],
            "ボラ相関": a["ボラ相関"], "ボラ 偶然の上限": a["ボラ範囲"][1], "リターン相関": a["リターン相関"], "リターン 偶然の範囲": pair(a["リターン範囲"]),
            "実験1": "支持" if ok1 else "一部不支持",
            "予測相関": b["予測相関"], "予測下": b["予測範囲"][0], "予測上": b["予測範囲"][1],
            "外れ相関": b["外れ相関"], "外れ下": b["外れ範囲"][0], "外れ上": b["外れ範囲"][1], "外れ 開始日21通り": pair(b["外れ開始日"]),
            "外れ p（負の側）": b["外れp負側"], "検出できる相関": b["外れ検出できる相関"], "実験2": b["判定"],
            "差（年率）": e["差"], "区間下": e["区間"][0], "区間上": e["区間"][1], "検出できる差": e["検出できる差"], "平均比率": e["平均比率"],
            "90%以上の日": e["90%以上の日"], "比の縮小": e["比の縮小"], "最悪1% 調整": e["最悪1% 調整"], "最悪1% 固定": e["最悪1% 固定"],
            "1年ボラ 調整": pair(e["1年ボラ 調整"], ".0%"), "1年ボラ 固定": pair(e["1年ボラ 固定"], ".0%")}


if __name__ == "__main__":
    with ProcessPoolExecutor(c.WORKERS) as ex:
        t = pd.DataFrame(ex.map(one, [us_market(), sp500(), *others()]))
    t.to_csv(c.OUT / "v07_markets.csv", index=False)
    f2, p1 = "{:+.2f}".format, "{:+.1%}".format
    print(t[["市場", "期間", "期間数", "ボラ相関", "ボラ 偶然の上限", "リターン相関", "リターン 偶然の範囲", "実験1"]].to_string(index=False, float_format=f2), "\n")
    print(t[["市場", "予測相関", "予測下", "予測上", "外れ相関", "外れ下", "外れ上", "外れ 開始日21通り", "外れ p（負の側）", "検出できる相関", "実験2"]].to_string(
        index=False, float_format=f2, formatters={"外れ p（負の側）": "{:.4f}".format}), "\n")
    print(t[["市場", "差（年率）", "区間下", "区間上", "検出できる差", "平均比率", "90%以上の日", "比の縮小", "最悪1% 調整", "最悪1% 固定", "1年ボラ 調整", "1年ボラ 固定"]].to_string(index=False, float_format=p1))

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True, sharex=True, gridspec_kw={"wspace": 0.06})
    y = range(len(t))[::-1]
    for ax, k, title in ((axes[0], "予測", "予測できた分とリターンの相関"), (axes[1], "外れ", "予測が外れた分とリターンの相関")):
        ax.barh(y, t[k + "上"] - t[k + "下"], left=t[k + "下"], height=0.46, color=c.C_BAND, label="偶然でも95%が収まる範囲（符号反転2,000通り）")
        out = (t[k + "相関"] < t[k + "下"]) | (t[k + "相関"] > t[k + "上"])
        for i, v, o in zip(y, t[k + "相関"], out):
            ax.plot(v, i, "o", ms=8, mfc=c.C_BLUE if o else "white", mec=c.C_BLUE, mew=1.8)
            ax.text(v, i + 0.33, f"{v:+.2f}", ha="center", va="bottom", color=c.C_INK, fontsize=9)
        ax.axvline(0, color=c.C_GRAY, lw=1)
        ax.set_title(title)
        ax.set(xlim=(-0.68, 0.42), ylim=(-0.6, len(t) - 0.2))
        ax.grid(True, axis="x")
    axes[0].set_yticks(list(y), [f"{n}\n{p}" for n, p in zip(t["市場"], t["期間"])], fontsize=9)
    fig.text(0.01, 0.0, "灰色の帯：上げ下げだけをランダムに入れ替えた2,000通りで、相関の95%が収まる範囲。● 帯の外　○ 帯の中（関係を検出できない）", color=c.C_GRAY, fontsize=8.5)
    c.save(fig, "v07_markets.png")
