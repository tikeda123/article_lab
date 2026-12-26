"""v05: 実験3。予測に応じて保有量を変えると、利益とリスク量はどう変わるか。感度確認はすべて載せる。"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
from data import sp500, sp500_price, us_market, vix
from experiments import future_vol, pair, past_vol, sizing


def case(job):
    key, label = job
    us = us_market()
    p = len(us.r)
    i90 = int(us.r.index.searchsorted(pd.Timestamp("1990-01-02")))
    if key == "main":
        e = sizing(us)
    elif key == "sp500":
        e = sizing(sp500())
    elif key == "price":
        e = sizing(sp500_price())
    elif key == "every21":
        e = sizing(us, every=21)
        e["開始日"] = [sizing(us, every=21, first=us.init + k, ci=False)["差"] for k in range(c.H)]
    elif key.startswith("past"):
        e = sizing(us, past_vol(us, int(key[4:])))
    elif key == "cap150":
        e = sizing(us, cap=1.5)
    elif key.startswith("cost"):
        e = sizing(us, cost=float(key[4:]) / 1e4)
    elif key == "sqrt252":
        e = sizing(us, ppy=np.full(p, 252.0))
    elif key == "har1990":
        e = sizing(us, first=i90)
    elif key == "vix1990":
        v = vix().reindex(us.r.index, method="ffill").values
        e = sizing(us, (np.log(v) - 0.5 * np.log(us.ppy))[:, None], first=i90)
    elif key == "future":
        e = sizing(us, future_vol(us))
    return key, label, e


CASES = [("main", "主：回帰予測、毎日判断"), ("sp500", "S&P 500（1969〜2023年）"), ("price", "S&P 500 価格のみ（1960〜2023年）"),
         ("every21", "21日ごとに判断"), ("past10", "直近10日の実績"), ("past21", "直近21日の実績"), ("past42", "直近42日の実績"),
         ("past63", "直近63日の実績"), ("past126", "直近126日の実績"), ("cap150", "上限150%"), ("cost0", "費用0%"), ("cost10", "費用0.10%"),
         ("cost20", "費用0.20%"), ("sqrt252", "年率換算を√252に固定"), ("har1990", "回帰予測（1990年〜）"), ("vix1990", "VIXで決める（1990年〜）"),
         ("future", "参考：未来のボラを知っている")]

if __name__ == "__main__":
    with ProcessPoolExecutor(c.WORKERS) as ex:
        res = list(ex.map(case, CASES))
    rows = []
    for _, label, e in res:
        rows.append({"設定": label, "開始": e["開始"], "年数": round(e["年数"], 1), "差（年率）": e["差"], "区間下": e["区間"][0], "区間上": e["区間"][1], "検出できる差": e["検出できる差"],
                     **{k: e[k] for k in ("シャープ 調整", "シャープ 固定", "固定比率", "平均比率", "90%以上の日", "年間売買", "年率ボラ")},
                     "1年ボラ 調整": pair(e["1年ボラ 調整"], ".0%"), "1年ボラ 固定": pair(e["1年ボラ 固定"], ".0%"),
                     **{k: e[k] for k in ("最大÷最小 調整", "最大÷最小 固定", "比の縮小", "最悪1% 調整", "最悪1% 固定", "最大下落 調整", "最大下落 固定", "3b")}})
    t = pd.DataFrame(rows)
    t.to_csv(c.OUT / "v05_sizing.csv", index=False)
    print("実験3a 固定保有との差（年率）")
    for r in rows:
        print(f"  {r['設定']:<22} {r['差（年率）']:+.2%}  [{r['区間下']:+.2%}, {r['区間上']:+.2%}]  シャープ {r['シャープ 調整']:.2f} 対 {r['シャープ 固定']:.2f}  売買 {r['年間売買']:.1f}倍/年  比率90%以上の日 {r['90%以上の日']:.0%}")
    print(f"  21日ごとの判断で開始日を21通りずらした範囲： {pair((min(res[3][2]['開始日']), max(res[3][2]['開始日'])), '+.2%')}")
    print("\n実験3b リスク量")
    for r in rows:
        print(f"  {r['設定']:<22} 1年ボラ {r['1年ボラ 調整']} 対 {r['1年ボラ 固定']}  最大÷最小 {r['最大÷最小 調整']:.1f} 対 {r['最大÷最小 固定']:.1f}（{r['比の縮小']:+.0%}縮小）"
              f"  最悪1%の日 {r['最悪1% 調整']:.2%} 対 {r['最悪1% 固定']:.2%}  最大下落 {r['最大下落 調整']:.0%} 対 {r['最大下落 固定']:.0%}  3b {'成立' if r['3b'] else '不成立'}")

    d, z, f = res[0][2]["path"]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(d, 100 * f, color=c.C_ORANGE, lw=1.6, label="固定保有（全体のボラティリティは同じ）")
    ax.plot(d, 100 * z, color=c.C_BLUE, lw=1.6, label="予測に応じて保有量を変える")
    ax.set(ylabel="直近1年のボラティリティ（年率%）", ylim=(0, 46), xlim=(d[0], d[-1]))
    ax.set_title(f"引き受けるリスクの量：固定保有は{100 * f.min():.0f}〜{100 * f.max():.0f}%、調整すると{100 * z.min():.0f}〜{100 * z.max():.0f}%")
    ax.grid(True, axis="y")
    ax.legend(frameon=False, loc="upper right", labelcolor=c.C_INK)
    fig.text(0.01, -0.03, "米国株（市場全体）の超過リターン。直近252営業日で計算。データ：Kenneth R. French Data Library", color=c.C_GRAY, fontsize=8.5)
    c.save(fig, "v05_year_vol.png")
