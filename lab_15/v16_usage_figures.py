"""v16: 「使い方」の記事に載せる図。計算は v11〜v14 の結果と、これまでの関数を使う。"""
from __future__ import annotations

from dataclasses import replace

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c
from data import FF as FF_CSV, sp500_price, us_market, vix
from engine import har_forecast, managed, period_sums, positions, rolling_vol, year_vol
from experiments import decompose, persistence

plt.rcParams.update({"font.size": 13, "axes.titlesize": 15, "axes.labelsize": 13})
C_AQUA = "#1baf7a"
FF = "データ：Kenneth R. French Data Library（米国株の市場全体、短期金利を引いた日次リターン）"
minus = plt.FuncFormatter(lambda v, _: f"{v:g}".replace("-", "−"))


def note(fig, text: str, y: float) -> None:
    fig.text(0.01, y, text, color=c.C_GRAY, fontsize=10, va="top", linespacing=1.5)


# 図8：続くのは値動きの大きさだけ（v09の図1と同じ見せ方で、1990年から）
us = us_market()
first = int(us.r.index.searchsorted(pd.Timestamp("1990-01-02")))  # 記事の米国株は、すべて1990年から
link = persistence(replace(us, r=us.r["1990":]))
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.2), gridspec_kw={"wspace": 0.26})
x, v = 100 * link["ret"], 100 * link["vol"]
a.scatter(x[:-1], x[1:], s=20, color=c.C_BLUE, alpha=0.45, lw=0)
lim = np.abs(x).max() * 1.08
a.set(xlim=(-lim, lim), ylim=(-lim, lim), xlabel="ある21営業日のリターン（%）", ylabel="次の21営業日（%）")
a.xaxis.set_major_formatter(minus)
a.yaxis.set_major_formatter(minus)
a.set_title(f"リターンは続かない（相関 {link['リターン相関']:+.2f}）".replace("-", "−"))
b.scatter(v[:-1], v[1:], s=20, color=c.C_BLUE, alpha=0.45, lw=0)
lim = (v.min() * 0.9, v.max() * 1.1)
b.set(xscale="log", yscale="log", xlim=lim, ylim=lim, xlabel="ある21営業日の値動きの大きさ（年率%）", ylabel="次の21営業日（年率%）")
for ax in (b.xaxis, b.yaxis):
    ax.set_major_locator(plt.FixedLocator([5, 10, 20, 40, 80]))
    ax.set_major_formatter(plt.FormatStrFormatter("%d"))
    ax.set_minor_locator(plt.NullLocator())
b.set_title(f"値動きの大きさは続く（相関 {link['ボラ相関']:+.2f}）")
for ax in (a, b):
    ax.grid(True)
note(fig, f"1990〜2025年を21営業日ごとに区切った{link['期間数']:,}期間。右の図は対数目盛。\n" + FF, -0.02)
c.save(fig, "usage_fig8_persistence.png")
g = decompose(us, first=first)

# 図1：同じ100万円でも、1日のふつうの値動きは変わる
yen = pd.Series(1e6 * rolling_vol(us.x, 21)[:, 0], us.r.index)["1990":] / 1e4
fig, ax = plt.subplots(figsize=(11, 4.8))
ax.plot(yen.index, yen, color=c.C_BLUE, lw=1.1)
ax.axhline(yen.median(), color=c.C_GRAY, lw=1.2, ls=(0, (5, 4)))
ax.annotate(f"真ん中の値\n{yen.median():.2f}万円", (1, yen.median()), xycoords=("axes fraction", "data"), xytext=(8, 0), textcoords="offset points", ha="left", va="center", color=c.C_INK, fontsize=11.5)
for a, b, text in (("2002", "2002", "ITバブルの崩壊"), ("2008", "2009", "金融危機"), ("2020", "2020", "コロナ"), ("2025", "2025", "2025年4月")):
    s = yen[a:b]
    ax.annotate(text, (s.idxmax(), s.max()), xytext=(0, 6), textcoords="offset points", ha="center", color=c.C_GRAY, fontsize=11.5)
ax.set(ylabel="1日の増減額（万円）", xlim=(yen.index[0], yen.index[-1]), ylim=(0, yen.max() * 1.12))
ax.set_title("100万円を持ち続けても、1日に増減する額は時期によって大きく違う")
ax.grid(True, axis="y")
note(fig, "直近21営業日の、日次リターンの二乗平均の平方根 × 100万円。1990〜2025年。\n" + FF, -0.01)
c.save(fig, "usage_yen_1990.png")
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

# 図7と図6：1990年からの、資産の増減の大きさ（図7）、資産の伸びと最高額からの下落（図6）。持ち方は v05 の「回帰予測（1990年〜）」と同じ
f = har_forecast(us.x, us.init)
w = positions(f, us.ppy, first)
z, fixed, ratio = managed(us.x, w, first)
days = us.r.index[first + 2:]
ADJ, FIX, ALL = "予測に応じて保有量を変える", f"固定保有（株{100 * ratio[0]:.0f}%）", "株100%のまま（参考）"
SAME = "固定保有の比率は、全期間で見た資産の増減の大きさが同じになるようにした。"

risk = pd.DataFrame({k: 100 * year_vol(x, us.ppy[first + 2:])[:, 0] for k, x in ((ADJ, z), (FIX, fixed))}, days[c.YEAR_ROWS - 1:])
fig, ax = plt.subplots(figsize=(11, 5))
ax.plot(risk.index, risk[FIX], color=c.C_ORANGE, lw=1.8, label=FIX)
ax.plot(risk.index, risk[ADJ], color=c.C_BLUE, lw=1.8, label=ADJ)
ax.set(ylabel="資産の増減の大きさ（直近1年、年率%）", ylim=(0, 41), xlim=(risk.index[0], risk.index[-1]))
for a, b, text in (("2002", "2003", "ITバブルの崩壊"), ("2009", "2010", "金融危機"), ("2020", "2021", "コロナ")):
    t = risk[a:b].max(axis=1)
    ax.annotate(text, (t.idxmax(), t.max()), xytext=(0, 7), textcoords="offset points", ha="center", color=c.C_GRAY, fontsize=11.5)
ax.set_title(f"固定保有は{risk[FIX].min():.0f}〜{risk[FIX].max():.0f}%、保有量を変えると{risk[ADJ].min():.0f}〜{risk[ADJ].max():.0f}%")
ax.grid(True, axis="y")
ax.legend(frameon=False, loc="upper left", labelcolor=c.C_INK)
note(fig, f"1990〜2025年。{SAME}直近252営業日で計算。\n" + FF, -0.02)
c.save(fig, "usage_fig7_risk.png")

ex = pd.DataFrame({ADJ: z[:, 0], FIX: fixed[:, 0], ALL: us.x[first + 2:, 0]}, days)  # 短期金利を引いたリターン
raw = pd.read_csv(FF_CSV, skiprows=4, header=0, names=["d", "mkt", "smb", "hml", "rf"], dtype=str)
raw = raw[raw["d"].str.strip().str.fullmatch(r"\d{8}", na=False)]
cash = pd.Series(raw["rf"].astype(float).to_numpy() / 100, pd.to_datetime(raw["d"].str.strip())).reindex(days)
assert cash.notna().all()
asset = 100 * (1 + ex.add(cash, axis=0)).cumprod()  # 100万円が何万円になったか。現金には短期金利がつく
fall = asset / asset.cummax().clip(lower=100) - 1
py = len(days) / ((days[-1] - days[0]).days / 365.25)
sharpe = lambda x: x.mean() / x.std(ddof=0) * py**0.5

fig, (a, b) = plt.subplots(2, 1, figsize=(11, 9.4), sharex=True, gridspec_kw={"hspace": 0.18, "height_ratios": (1, 1)})
for k, col, lw, dy in ((ALL, "#a09f98", 1.4, 5), (FIX, c.C_ORANGE, 1.8, -3), (ADJ, c.C_BLUE, 1.8, 0)):
    a.plot(days, asset[k], color=col, lw=lw, label=k)
    a.annotate(f"約{round(asset[k].iloc[-1], -1):,.0f}万円", (1, asset[k].iloc[-1]), xycoords=("axes fraction", "data"), xytext=(8, dy), textcoords="offset points", va="center", color=c.C_INK, fontsize=12)
    b.plot(days, 100 * fall[k], color=col, lw=1.2)
    low = fall[k].idxmin()
    b.plot(low, 100 * fall[k].min(), "o", ms=8, color=col, mec="white", mew=1.5, zorder=5)
    b.annotate(f"{100 * fall[k].min():.0f}%".replace("-", "−"), (low, 100 * fall[k].min()), xytext=(8, -4), textcoords="offset points", va="top", color=c.C_INK, fontsize=13, fontweight="bold")
tick = [100 * 2**k for k in range(6)]
a.set(yscale="log", ylim=(75, 5200), xlim=(days[0], days[-1]))
a.set_yticks(tick, [f"{v:,}万円" for v in tick])
a.yaxis.set_minor_locator(plt.NullLocator())
a.set_title("1990年の100万円は、いくらになったか")
h, l = a.get_legend_handles_labels()
a.legend(h[::-1], l[::-1], frameon=False, loc="upper left", labelcolor=c.C_INK)
b.set(ylim=(-64, 2), ylabel="最高額からの下落（%）")
b.yaxis.set_major_formatter(minus)
b.set_title("資産は、それまでの最高額から何%減ったか（●がMaxDD）")
for ax in (a, b):
    ax.grid(True, axis="y")
note(fig, f"上の図は1目盛りで2倍。現金には短期金利がつくとし、税金、物価の上昇、為替は考えていない。\n{SAME}\nデータ：Kenneth R. French Data Library（米国株の市場全体）", 0.065)
c.save(fig, "usage_growth_1990.png")
calm = ex.drop(ex["2008-09":"2009-03"].index)  # 結果を見た後に加えた計算：金融危機の7か月を除く
pd.DataFrame([{"持ち方": k, "開始": days[0].date(), "終了": days[-1].date(), "100万円が（万円）": asset[k].iloc[-1], "年率の伸び": (asset[k].iloc[-1] / 100) ** (py / len(days)) - 1, "シャープ": sharpe(ex[k]),
               "シャープ 金融危機の7か月を除く": sharpe(calm[k]), "最大の下落幅": fall[k].min(), "最大の下落の日": fall[k].idxmin().date(), "2000〜2003年の下落幅": fall[k]["2000":"2003"].min(), "2007〜2009年の下落幅": fall[k]["2007-10":"2009"].min()} for k in ex]).to_csv(c.OUT / "v16_growth.csv", index=False)
# 結果を見た後に加えた計算：1日に資産の3%を超えて減った日と増えた日の数（現金の金利を含む）
day = ex.add(cash, axis=0)
pd.DataFrame([{"持ち方": k, "日数": len(day), **{f"{v}%超減った日": int((day[k] < -v / 100).sum()) for v in (2, 3, 4, 5)}, **{f"{v}%超増えた日": int((day[k] > v / 100).sum()) for v in (2, 3, 4, 5)},
               "最も減った日": day[k].idxmin().date(), "最も減った日の損益": day[k].min(), "最も増えた日": day[k].idxmax().date(), "最も増えた日の損益": day[k].max()} for k in day]).to_csv(c.OUT / "v16_tails.csv", index=False)
# 結果を見た後に加えた計算：下落から元に戻すのに必要な上昇と年数、複利の伸びの内訳（1年あたり）
rows, span = [], (days[-1] - days[0]).days / 365.25
for k in day:
    v, avg, grow = asset[k], day[k].mean() * py, np.log1p(day[k]).sum() / span
    e = {"持ち方": k, "MaxDDから戻すのに必要な上昇": 1 / (1 + fall[k].min()) - 1, "平均の利益": avg, "複利の伸び": grow, "複利の目減り": grow - avg}
    for name, s, q in (("2000年", "2000", "2003"), ("2007年", "2007-07", "2009")):
        low = fall[k][s:q].idxmin()
        top = v[:low].idxmax()
        back = v[low:][v[low:] >= v[top]].index[0]
        e |= {f"{name}からの下落 最高額の日": top.date(), f"{name}からの下落 底の日": low.date(), f"{name}からの下落 戻った日": back.date(), f"{name}からの下落 年数": (back - top).days / 365.25}
    rows.append(e)
pd.DataFrame(rows).to_csv(c.OUT / "v16_recover.csv", index=False)
# 図9：なぜMaxDDを小さくしたいのか。2007年の最高額のときに100万円だった資産が、元の額に戻るまで
e = rows[-1]  # 株100%のまま
top, low, back = (pd.Timestamp(e[f"2007年からの下落 {k}"]) for k in ("最高額の日", "底の日", "戻った日"))
v = 100 * asset[ALL] / asset[ALL][top]
s = v["2006-10":"2012-09"]
assert s.idxmin() == low
fig, ax = plt.subplots(figsize=(11, 5))
ax.axvspan(top, back, color="#f3f2ee", lw=0)
ax.axhline(100, color=c.C_GRAY, lw=1.2, ls=(0, (5, 4)))
ax.plot(s.index, s, color=c.C_BLUE, lw=1.6)
for d, text, off, ha, va in ((top, f"{top.year}年{top.month}月\n100万円", (0, 9), "center", "bottom"), (low, f"{low.year}年{low.month}月　約{v[low]:.0f}万円", (0, -11), "center", "top"), (back, f"{back.year}年{back.month}月\nやっと元の額", (0, 9), "center", "bottom")):
    ax.plot(d, v[d], "o", ms=9, color=c.C_BLUE, mec="white", mew=1.5, zorder=5)
    ax.annotate(text, (d, v[d]), xytext=off, textcoords="offset points", ha=ha, va=va, color=c.C_INK, fontsize=13, fontweight="bold", linespacing=1.4)
ax.annotate("", (low, 33), (top, 33), arrowprops={"arrowstyle": "<->", "color": c.C_GRAY, "lw": 1.2})
ax.annotate("", (back, 33), (low, 33), arrowprops={"arrowstyle": "<->", "color": c.C_GRAY, "lw": 1.2})
ax.text(top + (low - top) / 2, 31, f"{(low - top).days / 365.25:.1f}年で半分以下に", ha="center", va="top", color=c.C_INK, fontsize=12.5)
ax.text(low + (back - low) / 2, 31, f"戻るまで、さらに{(back - low).days / 365.25:.1f}年", ha="center", va="top", color=c.C_INK, fontsize=12.5)
ax.set(ylim=(22, 122), xlim=(s.index[0], s.index[-1]), ylabel="資産（万円）")
ax.set_title("100万円だった資産は半分以下になり、戻るまで約4年半かかった".replace("約4年半", f"約{(back - top).days / 365.25:.1f}年"))
ax.grid(True, axis="y")
note(fig, "米国株を100%持ち続けた場合。配当を含み、税金、物価の上昇、為替は考えていない。\nデータ：Kenneth R. French Data Library（米国株の市場全体）", -0.01)
c.save(fig, "usage_dd_2007.png")
C_ALL = "#a09f98"
ROWS = ((ADJ, c.C_BLUE), (FIX, c.C_ORANGE), (ALL, C_ALL))

# 図10：減った割合と、元に戻すのに必要な上昇
fig, ax = plt.subplots(figsize=(11, 3.9))
for y, v in enumerate((80, 50, 30, 10)):
    need = 100 * v / (100 - v)
    ax.barh(y, -v, height=0.56, color=C_ALL)
    ax.barh(y, need, height=0.56, color=c.C_BLUE)
    ax.text(-v - 6, y, f"−{v}%", ha="right", va="center", color=c.C_INK, fontsize=14)
    ax.text(need + 6, y, f"+{need:.0f}%", ha="left", va="center", color=c.C_INK, fontweight="bold", fontsize=15)
ax.axvline(0, color=c.C_GRAY, lw=1)
ax.text(-8, 3.55, "資産が減った割合", ha="right", va="bottom", color=c.C_GRAY, fontsize=12.5)
ax.text(8, 3.55, "元に戻すのに必要な上昇", ha="left", va="bottom", color=c.C_GRAY, fontsize=12.5)
ax.set(xlim=(-125, 450), ylim=(-0.45, 3.95))
fig.suptitle("大きく減るほど、元に戻すのは急に難しくなる", x=0.01, ha="left", y=1.0, fontsize=16, fontweight="bold")
ax.set_axis_off()
note(fig, "必要な上昇 ＝ 減った割合 ÷（1 − 減った割合）。", 0.07)
c.save(fig, "usage_recovery.png")

# 図11：1日に3%を超えて動いた日の数
fig, ax = plt.subplots(figsize=(11, 3.7))
for y, (k, col) in zip((2, 1, 0), ROWS):
    down, rise = int((day[k] < -0.03).sum()), int((day[k] > 0.03).sum())
    ax.barh(y, -down, height=0.56, color=col)
    ax.barh(y, rise, height=0.56, color=col)
    ax.text(-down - 2, y, f"{down}日", ha="right", va="center", color=c.C_INK, fontweight="bold", fontsize=15)
    ax.text(rise + 2, y, f"{rise}日", ha="left", va="center", color=c.C_INK, fontweight="bold", fontsize=15)
ax.axvline(0, color="white", lw=2)
ax.text(-3, 2.5, "3%を超えて減った日", ha="right", va="bottom", color=c.C_GRAY, fontsize=12.5)
ax.text(3, 2.5, "3%を超えて増えた日", ha="left", va="bottom", color=c.C_GRAY, fontsize=12.5)
ax.set_yticks((2, 1, 0), (ADJ, FIX, ALL))
ax.set_xticks([])
ax.set(xlim=(-138, 125), ylim=(-0.4, 2.95))
ax.spines[["left", "bottom"]].set_visible(False)
ax.tick_params(axis="y", length=0, labelcolor=c.C_INK)
fig.suptitle("大きく減る日は減ったが、大きく増える日も減った", x=-0.08, ha="left", y=1.0, fontsize=16, fontweight="bold")
fig.text(-0.08, 0.05, f"1990〜2025年の{len(day):,}日のうちの日数。{SAME}\nデータ：Kenneth R. French Data Library（米国株の市場全体）", color=c.C_GRAY, fontsize=10, va="top", linespacing=1.5)
c.save(fig, "usage_tails.png")

# 図12：2つの大きな下落。最高額のときの資産を100万円とする
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.4), sharey=True, gridspec_kw={"wspace": 0.06})
for ax, name, title, end in ((axes[0], "2007年", "金融危機：急に荒れた。効果は大きい", "2012-10"), (axes[1], "2000年", "ITバブルの崩壊：長く続いた。効果は小さい", "2007-03")):
    for e, (k, col), up in ((rows[0], ROWS[0], True), (rows[2], ROWS[2], False)):
        top, low, back = (pd.Timestamp(e[f"{name}からの下落 {x}"]) for x in ("最高額の日", "底の日", "戻った日"))
        v = 100 * asset[k][top - pd.Timedelta(days=270):end] / asset[k][top]
        ax.plot(v.index, v, color=col, lw=1.7, label=k.replace("（参考）", ""), zorder=3 if up else 2)
        for d in (low, back):
            ax.plot(d, v[d], "o", ms=9, color=col, mec="white", mew=1.5, zorder=5)
        ax.annotate(f"底 約{v[low]:.0f}万円", (low, v[low]), xytext=(top + (low - top) * 0.52, v[low] - (0 if up else 3)), ha="right", va="center", color=c.C_INK, fontsize=13, fontweight="bold",
                    arrowprops={"arrowstyle": "-", "color": c.C_GRAY, "lw": 1, "shrinkB": 5}, zorder=6)
        high = 119 if up else 73
        ax.plot((back, back), (v[back], high - 0.5 if up else high + 0.5), color=col, lw=1.1, zorder=1)
        ax.text(back if up else pd.Timestamp(end) - pd.Timedelta(days=15), high, f"{(back - top).days / 365.25:.1f}年で元の額", ha="right", va="bottom" if up else "top", color=c.C_INK, fontsize=12.5)
    ax.axhline(100, color=c.C_GRAY, lw=1.1, ls=(0, (5, 4)), zorder=1)
    ax.set(xlim=(top - pd.Timedelta(days=270), pd.Timestamp(end)), ylim=(38, 124))
    ax.set_title(title, fontsize=14)
    ax.grid(True, axis="y")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
axes[0].set_ylabel("資産（万円）")
axes[0].set_yticks((40, 60, 80, 100))
axes[0].legend(frameon=False, loc="lower right", labelcolor=c.C_INK, fontsize=12, handlelength=1.3, borderaxespad=0.2)
note(fig, "それぞれ、下落が始まる前の最高額（2007年10月、2000年3月）のときの資産を100万円とした。\nデータ：Kenneth R. French Data Library（米国株の市場全体）", 0.01)
c.save(fig, "usage_two_falls.png")

# 図13：金額の配分と、資産の増減に占める割合
t = pd.read_csv(c.OUT / "v13_equal_risk.csv")
t = t[t["設定"] == "主：3市場、直近63日"]
fig, axes = plt.subplots(1, 2, figsize=(12.5, 3.9), sharey=True, gridspec_kw={"wspace": 0.07})
for ax, what, title in ((axes[0], "平均比率", "金額の配分（平均）"), (axes[1], "リスクの割合", "資産の増減に占める割合")):
    for y, h in ((1, "同じ金額"), (0, "予測に合わせる")):
        left = 0.0
        for (_, r), col in zip(t[t["持ち方"] == h].iterrows(), (c.C_BLUE, c.C_ORANGE, C_AQUA)):
            x = 100 * r[what]
            ax.barh(y, x, left=left, height=0.52, color=col, edgecolor="white", lw=2, label=r["市場"] if y else None)
            small = x < 5
            ax.text(left + x / 2, y + (0.3 if small else 0), f"{x:.0f}%", ha="center", va="bottom" if small else "center", color=c.C_INK if small or col == C_AQUA else "white", fontweight=None if small else "bold", fontsize=12 if x < 12 else 14)
            left += x
    ax.set_title(title, fontsize=14)
    ax.set(xlim=(0, 100), ylim=(-0.4, 1.5))
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", length=0, labelcolor=c.C_INK)
axes[0].set_yticks((1, 0), ("同じ金額ずつ", "値動きの大きさに\n合わせて配分"))
axes[0].legend(frameon=False, loc="upper left", bbox_to_anchor=(-0.02, 0.02), ncols=3, labelcolor=c.C_INK)
fig.suptitle("金額を3等分しても、資産の増減の大半はビットコインから来る", x=0.01, ha="left", y=1.06, fontsize=16, fontweight="bold")
note(fig, f"{t['開始'].iloc[0][:4]}〜{t['終了'].iloc[0][:4]}年。直近63日の値動きの大きさの逆数で配分し、21営業日ごとに見直した。データ：Yahoo Finance、FXの1時間足。", -0.03)
c.save(fig, "usage_money_risk.png")

# 記事の先頭の画像
fig = plt.figure(figsize=(12.8, 6.7))
fig.text(0.05, 0.90, "ボラティリティをどう使うのか", fontsize=33, fontweight="bold", va="top", color=c.C_INK)
fig.text(0.05, 0.795, "―― なぜMaxDDを下げる必要があるのか", fontsize=25, fontweight="bold", va="top", color=c.C_INK)
fig.text(0.05, 0.685, "利益を増やす道具ではなく、途中でやめずに投資を続けるための道具", fontsize=17, va="top", color=c.C_GRAY)
ax = fig.add_axes((0.05, 0.10, 0.90, 0.47))
ax.fill_between(days, 100 * fall[ALL], 0, color="#d3d2cb", lw=0)
ax.plot(days, 100 * fall[ADJ], color=c.C_BLUE, lw=1.2)
for k, side, col, text in ((ALL, 1, "#7d7c75", "株を100%持ち続ける"), (ADJ, -1, c.C_BLUE, "荒れそうなときに減らす")):
    low, v = fall[k].idxmin(), 100 * fall[k].min()
    ax.plot(low, v, "o", ms=11, color=col, mec="white", mew=1.8, zorder=5)
    for gap, s, style in ((12, f"−{-v:.0f}%", {"fontsize": 22, "fontweight": "bold"}), (94, text, {"fontsize": 14})):
        ax.annotate(s, (low, v), xytext=(side * gap, -2), textcoords="offset points", ha="left" if side > 0 else "right", va="center", color=c.C_INK, **style)
ax.set(xlim=(days[0], days[-1]), ylim=(-61, 0))
ax.set_yticks([])
ax.spines[["left", "bottom"]].set_visible(False)
ax.tick_params(axis="x", length=0)
fig.text(0.05, 0.035, "米国株の資産が、それまでの最高額から何%減っていたか（1990〜2025年）。データ：Kenneth R. French Data Library", fontsize=10.5, va="top", color=c.C_GRAY)
fig.savefig(c.OUT / "usage_header.png", facecolor="white")
plt.close(fig)
print("  -> results/usage_header.png")
held = pd.Series(w[first + 2:, 0], days)
top, low = asset[ADJ]["2000":"2002"].idxmax(), fall[ADJ]["2000":"2003"].idxmin()
pd.DataFrame([{"リターン相関": link["リターン相関"], "リターン相関 偶然の下": link["リターン範囲"][0], "リターン相関 偶然の上": link["リターン範囲"][1], "ボラ相関": link["ボラ相関"], "期間数": link["期間数"],
               **{f"予測 {n}": g["予測3群"][k][0] for k, n in enumerate(("小さい", "中くらい", "大きい"))}, "予測より荒れた": g["外れ3群"][2][0],
               "ITバブル 最高額の日": top.date(), "ITバブル 底の日": low.date(), "ITバブルの平均比率": held[top:low].mean(), "固定の比率": ratio[0], "1997年10月27日の比率": held["1997-10-27"]}]).to_csv(c.OUT / "v16_since1990.csv", index=False)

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
