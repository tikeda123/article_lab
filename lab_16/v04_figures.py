"""results/ の図（fig1、2、4〜6）を描く。fig5とfig6には data/market.csv が必要。"""
from __future__ import annotations

import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

from model import DOWN, MARKET, OUT, Contract, buy_every_month, load_market, month_ends, premium  # noqa: E402

GRAY, BLUE, ORANGE, MUTED = "#8a8a8a", "#257de0", "#f47230", "#666666"
JAPANESE = ("Hiragino Sans", "Yu Gothic", "Meiryo", "Noto Sans CJK JP", "Noto Sans JP", "IPAexGothic", "TakaoGothic")
installed = {f.name for f in font_manager.fontManager.ttflist}
fonts = [f for f in JAPANESE if f in installed]
if not fonts:
    print("  日本語フォントが見つからないので、図の文字が□になります。Noto Sans CJK JP などを入れてください。")
plt.rcParams.update({
    "font.family": [*fonts[:1], "DejaVu Sans"], "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": "#c9c9c9", "text.color": "#191919", "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
    "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "axes.axisbelow": True, "lines.linewidth": 2, "lines.solid_capstyle": "round", "xtick.major.size": 0, "ytick.major.size": 0,
})


def signed(v: float, digits: int = 0) -> str:
    return f"{v:+.{digits}f}%".replace("-", "−")


def percent_axis(axis) -> None:
    axis.set_major_formatter(lambda v, _: signed(v) if v else "0%")


def save(fig, name: str) -> None:
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> results/{name}")


move = [x / 2 for x in range(-100, 61)]  # 満期の株価（今と比べて%）


def payoff(down: float) -> list[float]:
    """満期の、株＋プットの損益（株の額に対して%）"""
    return [x + max(-100 * down - x, 0) - 100 * premium(down) for x in move]


def figure1() -> None:
    both = payoff(DOWN)
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.5), sharey=True, gridspec_kw={"wspace": 0.22})
    for ax, y, title, color in zip(axes, (move, [b - x for b, x in zip(both, move)], both), ("株だけ", "プットだけ", "株＋プット"), (GRAY, ORANGE, BLUE)):
        ax.axhline(0, color="#a8a8a8", lw=1)
        ax.plot(move, y, color=color, lw=2.4)
        ax.set_title(title, loc="left", fontsize=12, pad=8, weight="bold")
        ax.set(xlim=(-50, 30), ylim=(-52, 36), xticks=[-40, -20, 0, 20])
        ax.set_xlabel("満期の株価（今と比べて）", fontsize=9.5)
        percent_axis(ax.xaxis)
        percent_axis(ax.yaxis)
    axes[0].set_ylabel("損益（株の額に対して）", fontsize=9.5)
    axes[1].text(28, 3, "株が上がれば\n保険料だけを失う", fontsize=9, ha="right", va="bottom")
    axes[1].text(-27, 21, "15%より下げた分を\n受け取る", fontsize=9, va="bottom")
    axes[2].plot(move, move, color=GRAY, lw=1.2, alpha=0.55)
    axes[2].text(-48, -15, f"損失は\n{-min(both):.1f}%で止まる", fontsize=9, va="bottom")
    axes[2].text(-29, -38, "株だけ", fontsize=9, color=MUTED)
    save(fig, "fig1_payoff.png")


def figure2() -> None:
    fig, ax = plt.subplots(figsize=(7.6, 3.9))
    ax.axhline(0, color="#a8a8a8", lw=1)
    ax.plot(move, move, color=GRAY)
    for down, color in ((0.10, "#84b9f3"), (0.15, BLUE), (0.20, "#0e3d7e")):
        y = payoff(down)
        ax.plot(move, y, color=color, lw=2.2)
        ax.annotate(f"{100 * down:.0f}%下  最大損失 {-min(y):.1f}%", (-50, min(y)), xytext=(-51.5, min(y)), ha="right", va="center", fontsize=9.5, annotation_clip=False)
    ax.text(-33, -39, "株だけ", fontsize=9.5, color=MUTED)
    ax.set(xlim=(-50, 20), ylim=(-46, 22), xticks=range(-50, 21, 10))
    ax.yaxis.tick_right()
    percent_axis(ax.xaxis)
    percent_axis(ax.yaxis)
    ax.set_xlabel("満期の株価（今と比べて）", fontsize=9.5)
    save(fig, "fig2_strikes.png")


def figure4() -> None:
    cost = {v: 100 * premium(vix=v / 100, vix3m=None) for v in range(10, 81)}
    fig, ax = plt.subplots(figsize=(7.6, 3.4))
    ax.plot(list(cost), list(cost.values()), color=BLUE, lw=2.4)
    for v, label in ((15, "穏やかな時"), (40, "大きな不安"), (80, "パニック")):
        ax.plot([v], [cost[v]], "o", ms=8, color=BLUE, mec="white", mew=2)
        ax.annotate(f"{label}\nVIX {v}：{cost[v]:.1f}%", (v, cost[v]), xytext=(-30, 17) if v == 15 else (-8, 9), textcoords="offset points", ha="left" if v == 15 else "right", fontsize=9.5)
    ax.set(xlim=(8, 84), ylim=(0, 11.5))
    ax.set_xlabel("買う日のVIX", fontsize=9.5)
    ax.set_ylabel("1年分の保険料（株価に対して）", fontsize=9.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="x", visible=False)
    save(fig, "fig4_vix.png")


def figure5(market) -> None:
    contracts = buy_every_month(market)
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    ax.plot([-50, 65], [-50, 65], color="#a8a8a8", lw=1.2)
    ax.axhline(0, color="#c9c9c9", lw=1)
    ax.axvline(0, color="#c9c9c9", lw=1)
    ax.scatter([c.stock_return(c.end) for c in contracts], [c.insured_return(c.end) for c in contracts], s=20, color=BLUE, alpha=0.45, lw=0)
    ax.set(xlim=(-48, 62), ylim=(-48, 62))
    percent_axis(ax.xaxis)
    percent_axis(ax.yaxis)
    ax.set_xlabel("株だけの1年間の損益", fontsize=9.5)
    ax.set_ylabel("株＋プットの1年間の損益", fontsize=9.5)
    line = {"arrowstyle": "-", "color": GRAY, "lw": 1}
    ax.text(40, 47, "差がない線", fontsize=9, color=MUTED, ha="right")
    ax.annotate("大きく下げた年も\n損失は約17%で止まる", (-34, -15.8), xytext=(-46, 6), fontsize=9.5, arrowprops=line)
    ax.annotate("上げた年は、保険料の分だけ\n線の下になる", (30, 26.5), xytext=(24, -8), fontsize=9.5, arrowprops=line)
    save(fig, "fig5_history.png")


def figure6(market) -> None:
    end_of = {market.date[i][:7]: i for i in month_ends(market)}
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.9), sharey=True, gridspec_kw={"wspace": 0.24})
    for ax, year in zip(axes, (2008, 2020)):
        c = Contract(market, end_of[f"{year - 1}-12"], end_of[f"{year}-12"])
        days = range(c.start, c.end + 1)
        dates = [datetime.date.fromisoformat(market.date[i]) for i in days]
        stock = [c.stock_return(i) for i in days]
        insured = [c.insured_return(i) if i > c.start else 0.0 for i in days]
        ax.axhline(0, color="#a8a8a8", lw=1)
        for y, color, label, lw in ((stock, GRAY, "株だけ", 1.8), (insured, BLUE, "株＋プット", 2.2)):
            ax.plot(dates, y, color=color, lw=lw, label=label)
            ax.plot([dates[-1]], [y[-1]], "o", ms=7, color=color, mec="white", mew=1.5)
            shift = 0 if year == 2008 else 4 if y is stock else -4
            ax.annotate(signed(y[-1], 1), (dates[-1], y[-1]), xytext=(8, shift), textcoords="offset points", va="center", fontsize=9.5, annotation_clip=False)
        j = stock.index(min(stock))
        text = f"{dates[j].month}月{dates[j].day}日\n株だけ {signed(stock[j], 1)}\n株＋プット {signed(insured[j], 1)}"
        if year == 2008:
            ax.annotate(text, (dates[j], stock[j]), xytext=(-78, 2), textcoords="offset points", ha="right", va="bottom", fontsize=9, arrowprops={"arrowstyle": "-", "color": "#a8a8a8", "lw": 0.8})
        else:
            ax.annotate(text, (dates[j], stock[j]), xytext=(12, 2), textcoords="offset points", va="center", fontsize=9)
        ax.set_title(f"{year - 1}年末に買った場合（{year}年）", loc="left", fontsize=11.5, pad=8, weight="bold")
        percent_axis(ax.yaxis)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
        ax.xaxis.set_major_formatter(lambda v, _: f"{mdates.num2date(v).month}月")
        ax.grid(axis="x", visible=False)
    axes[0].legend(frameon=False, loc="upper left", ncol=2, fontsize=9.5)
    save(fig, "fig6_2008_2020.png")


figure1()
figure2()
figure4()
if MARKET.exists():
    data = load_market()
    figure5(data)
    figure6(data)
else:
    print("  fig5とfig6は、data/market.csv がないので描きません。")
