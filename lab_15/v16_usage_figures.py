"""v16: 「使い方」の記事に載せる図。計算は v11〜v14 の結果と、これまでの関数を使う。"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
from data import sp500_price, us_market, vix
from engine import har_forecast, period_sums, rolling_vol

plt.rcParams.update({"font.size": 13, "axes.titlesize": 15, "axes.labelsize": 13})
C_AQUA = "#1baf7a"
FF = "データ：Kenneth R. French Data Library（米国株の市場全体、短期金利を引いた日次リターン）"
minus = plt.FuncFormatter(lambda v, _: f"{v:g}".replace("-", "−"))


def note(fig, text: str, y: float) -> None:
    fig.text(0.01, y, text, color=c.C_GRAY, fontsize=10, va="top", linespacing=1.5)


# 図1：同じ100万円でも、1日のふつうの値動きは変わる
us = us_market()
yen = pd.Series(1e6 * rolling_vol(us.x, 21)[:, 0], us.r.index).dropna() / 1e4
fig, ax = plt.subplots(figsize=(11, 4.8))
ax.plot(yen.index, yen, color=c.C_BLUE, lw=1.1)
ax.axhline(yen.median(), color=c.C_GRAY, lw=1.2, ls=(0, (5, 4)))
ax.annotate(f"真ん中の値\n{yen.median():.2f}万円", (1, yen.median()), xycoords=("axes fraction", "data"), xytext=(8, 0), textcoords="offset points", ha="left", va="center", color=c.C_INK, fontsize=11.5)
for a, b, text in (("1929", "1930", "1929年の暴落"), ("1987", "1988", "1987年の急落"), ("2008", "2009", "金融危機"), ("2020", "2020", "コロナ")):
    s = yen[a:b]
    ax.annotate(text, (s.idxmax(), s.max()), xytext=(0, 6), textcoords="offset points", ha="left" if a == "1929" else "center", color=c.C_GRAY, fontsize=11.5)
ax.set(ylabel="1日の増減額（万円）", xlim=(yen.index[0], yen.index[-1]), ylim=(0, yen.max() * 1.12))
ax.set_title("100万円を持ち続けても、1日に増減する額は時期によって大きく違う")
ax.grid(True, axis="y")
note(fig, "直近21営業日の、日次リターンの二乗平均の平方根 × 100万円。1928〜2025年。\n" + FF, -0.01)
c.save(fig, "usage_fig1_yen.png")
pd.DataFrame([{"最小": yen.min(), "5%": yen.quantile(0.05), "中央": yen.median(), "95%": yen.quantile(0.95), "最大": yen.max(), "最大の日": yen.idxmax().date(), "最小の日": yen.idxmin().date()}]).to_csv(c.OUT / "v16_yen.csv", index=False)

# 図2：損切りに当たる割合
e = pd.read_csv(c.OUT / "v12_stop_width_extra.csv").iloc[0]
fig, axes = plt.subplots(1, 3, figsize=(11, 4.6), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, k, title in zip(axes, ("固定", "予測", "回帰"), ("いつも同じ幅", "直近21日の値動きに合わせる", "回帰の予測に合わせる")):
    v = [100 * e[f"{k} 当たり {g}"] for g in ("静か", "中", "荒れ")]
    ax.bar(range(3), v, width=0.55, color=c.C_BLUE)
    for i, x in enumerate(v):
        ax.text(i, x + 0.8, f"{x:.0f}%", ha="center", va="bottom", color=c.C_INK, fontweight="bold", fontsize=14)
    ax.set_xticks(range(3), ("静か", "中くらい", "荒れ"))
    ax.set(xlim=(-0.6, 2.6), ylim=(0, 50))
    ax.set_title(title, fontsize=14)
    ax.grid(True, axis="y")
axes[0].set_ylabel("損切りに当たった割合（%）")
axes[1].set_xlabel("建てる前の、直近21日の値動きの大きさ")
note(fig, f"ドル円の1時間足、{e['開始'][:4]}〜{e['終了'][:4]}年の{e['日数']:,}日。毎日、買いと売りの両方を建て、損切りか5営業日後に手じまう。\n右端は、最初の結果を見た後に加えた分析。", -0.05)
c.save(fig, "usage_fig2_stop.png")

# 図3：リスクの割合
t = pd.read_csv(c.OUT / "v13_equal_risk.csv")
t = t[t["設定"] == "主：3市場、直近63日"]
fig, ax = plt.subplots(figsize=(11, 3.9))
for y, h in ((1, "同じ金額"), (0, "予測に合わせる")):
    left = 0.0
    for (_, r), col in zip(t[t["持ち方"] == h].iterrows(), (c.C_BLUE, c.C_ORANGE, C_AQUA)):
        w = 100 * r["リスクの割合"]
        ax.barh(y, w, left=left, height=0.52, color=col, edgecolor="white", lw=2, label=r["市場"] if y else None)
        if w > 5:
            ax.text(left + w / 2, y, f"{w:.0f}%", ha="center", va="center", color="white" if col != C_AQUA else c.C_INK, fontweight="bold", fontsize=14)
        else:
            ax.text(left + w / 2, y + 0.31, f"{w:.0f}%", ha="center", va="bottom", color=c.C_INK, fontsize=12)
        left += w
ax.set_yticks((1, 0), ("同じ金額ずつ", "値動きの大きさに\n合わせて配分"))
ax.set(xlim=(0, 100), ylim=(-0.45, 1.75), xlabel="資産全体の増減に占める割合（%）")
ax.set_title("同じ金額ずつ持つと、資産の増減の大半はビットコインから来る", pad=34)
ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, labelcolor=c.C_INK)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0, labelcolor=c.C_INK)
note(fig, f"{t['開始'].iloc[0][:4]}〜{t['終了'].iloc[0][:4]}年。直近63日の値動きの大きさの逆数で配分し、21営業日ごとに見直した。データ：Yahoo Finance、FXの1時間足。", -0.06)
c.save(fig, "usage_fig3_share.png")

# 図5：株を減らすと、資産の増減はどう変わるか（説明のための例。実データではない）
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True, gridspec_kw={"wspace": 0.12, "width_ratios": (3, 2)})
rows = ((2, 100, 1), (1, 100, 2), (0, 50, 2))  # 位置、株（万円）、株価の1日の動き（%）
for y, stock, move in rows:
    a.barh(y, stock, height=0.5, color=c.C_BLUE, edgecolor="white", lw=2)
    a.text(stock / 2, y, f"株 {stock}万円", ha="center", va="center", color="white", fontweight="bold", fontsize=14)
    if stock < 100:
        a.barh(y, 100 - stock, left=stock, height=0.5, color=c.C_BAND, edgecolor="white", lw=2)
        a.text(50 + stock / 2, y, f"現金 {100 - stock}万円", ha="center", va="center", color=c.C_INK, fontweight="bold", fontsize=14)
    change = stock * move / 100
    b.barh(y, change, height=0.5, color=c.C_ORANGE)
    b.text(change + 0.05, y, f"{change:g}万円", ha="left", va="center", color=c.C_INK, fontweight="bold", fontsize=15)
    b.text(0, y - 0.29, f"株 {stock}万円 × {move}%", ha="left", va="top", color=c.C_GRAY, fontsize=11.5)
a.set_yticks([r[0] for r in rows], ("静かな時期（株価が1%動く）\n株を100万円持つ", "荒れた時期（株価が2%動く）\n株をそのまま持つ", "荒れた時期（株価が2%動く）\n株を半分に減らす"))
a.set_title("持っている資産（合計100万円）", fontsize=14)
b.set_title("資産の1日の増減額", fontsize=14)
a.set(xlim=(0, 100), ylim=(-0.6, 2.4))
b.set(xlim=(0, 2.6))
for ax in (a, b):
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelcolor=c.C_INK)
fig.suptitle("株価が2倍動く時期は、株を半分にすれば、資産の増減は変わらない", x=0.01, ha="left", y=1.03, fontsize=16, fontweight="bold")
note(fig, "説明のための例で、実データではない。増減額は、増える場合と減る場合のどちらもある。", 0.05)
c.save(fig, "usage_fig5_example.png")

# 図4：オプションの買い手の損益（めやす）
s = sp500_price()
f = har_forecast(s.x, s.init)[:, 0]
st = np.arange(int(s.r.index.searchsorted(pd.Timestamp("1990-01-02"))), len(s.r) - c.H, c.H)
lv = period_sums(s.x, st)[1][:, 0]
V, R = vix().reindex(s.r.index, method="ffill").to_numpy()[st], np.exp(lv) * 252**0.5
buy = 100 * (R**2 - V**2) / (2 * V)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True, gridspec_kw={"wspace": 0.08})
rows = []
for ax, name, x, title, lab, xl in ((axes[0], "予測", f[st], "事前の予測では、差が小さい", ("低い", "中くらい", "高い"), "期間の前に予測した値動きの大きさ"),
                                    (axes[1], "外れ", lv - f[st], "平均がプラスなのは、予測より荒れた期間だけ", ("予測より\n静か", "ほぼ\n予測どおり", "予測より\n荒れた"), "期間が終わってからわかること")):
    g = np.searchsorted(np.quantile(x, [1 / 3, 2 / 3]), x)
    m = [buy[g == k].mean() for k in range(3)]
    h = [1.96 * buy[g == k].std(ddof=1) / (g == k).sum() ** 0.5 for k in range(3)]
    rows += [{"分け方": name, "群": k, "平均": m[k], "95%の幅": h[k], "期間数": int((g == k).sum())} for k in range(3)]
    ax.bar(range(3), m, width=0.52, color=c.C_BLUE)
    ax.errorbar(range(3), m, yerr=h, fmt="none", ecolor=c.C_GRAY, capsize=6, lw=1.6)
    for i in range(3):
        up = m[i] > 0
        ax.text(i, m[i] + (h[i] + 0.25) * (1 if up else -1), f"{m[i]:+.1f}".replace("-", "−"), ha="center", va="bottom" if up else "top", color=c.C_INK, fontweight="bold", fontsize=14)
    ax.axhline(0, color=c.C_GRAY, lw=1)
    ax.set_xticks(range(3), lab)
    ax.set(xlabel=xl, xlim=(-0.6, 2.6))
    ax.yaxis.set_major_formatter(minus)
    ax.set_title(title, fontsize=14)
    ax.grid(True, axis="y")
lo, hi = axes[0].get_ylim()
axes[0].set_ylim(lo - 0.8, hi + 0.8)
axes[0].set_ylabel("買い手の損益のめやす（ポイント）")
note(fig, f"S&P 500とVIX、1990〜2023年の{len(st)}期間（21営業日ごと）。VIXの値で売買できたとみなした計算で、費用は含まない。縦線は95%区間。\nデータ：Yahoo Finance", -0.09)
c.save(fig, "usage_fig4_options.png")
pd.DataFrame(rows).to_csv(c.OUT / "v16_options_groups.csv", index=False)

# 損失の見積もり：1日の値動きの大きさ（直近ほど重くする平均）の何倍を見ておけばよいか
near = us.r.pow(2).ewm(alpha=0.06, adjust=False).mean().pow(0.5).shift(1)
z = (us.r / near).iloc[1000:]
loss = pd.DataFrame([{"日数": len(z), "1.65倍を超えた割合": (z < -1.65).mean(), "2.33倍を超えた割合": (z < -2.33).mean(), "20日に1日の倍率": -z.quantile(0.05), "100日に1日の倍率": -z.quantile(0.01)}])
loss.to_csv(c.OUT / "v16_loss.csv", index=False)
print("\n損失の見積もり（米国株、直近ほど重くする平均）")
print(loss.T.to_string(header=False))
