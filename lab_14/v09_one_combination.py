"""v09: 代表的な組み合わせを1つだけ決めて、ドル円で検証する。

以下の規則と合格の基準は、成績を計算する前に決めた（2026-12-20）。結果を見て変えない。

規則（移動平均 ＋ MACD ＋ RSI、損切りと利確つき）
  1. 方向　　：日足の終値が200日移動平均より上なら買いだけ、下なら売りだけ
  2. きっかけ：4時間足の MACD(12/26/9) が、その方向にシグナルを抜けた
  3. 見送り　：4時間足の RSI(14) が70以上なら買わない、30以下なら売らない
  4. 売買　　：次の4時間足の始値。同時に持つのは1つだけ。借入なし
  5. 手じまい：損切りは 2 × ATR(14)、利確は 4 × ATR(14)（損失1に対して利益2）。ほかの手じまいはしない

約定の仮定：同じ1時間の中で損切りと利確の両方に届いたら、損切りとする。窓を開けて損切りを越えたら、その始値で約定。
費用：往復 0.6 pips。0〜1時台に手じまいになった時だけ、広いスプレッド（往復 2.1 pips の片道分）を払う。スワップ込み。

合格の基準（4つすべて）
  A. ドル円で、費用込みの平均がプラスで t が 2 以上
  B. 前半（2017年まで）と後半（2018年から）の両方でプラス
  C. 同じ方向の条件で、売買の時刻だけを偶然に選んだ 2,000通りの上位5%に入る
  D. 同じ規則をそのまま当てた、ほかの3市場のうち2つ以上でプラス

注意：v01 で、ドル円の MACD 系が比較的良かったことを先に見ている。だから、規則を変えずに当てる D を重く見る。
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, replace

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import C_BLUE, C_GRAY, C_GREEN, C_ORANGE, COST_BASE, COST_WIDE, FIRST_TRADE_HOUR, OUT, PAIRS, SPLIT, Market, check, load_market, require_data, save
from engine import annual, make_bars, t_stat, to_daily
from methods import ema, rsi, sma, wilder

RANDOM = 2000
WIDE_RATIO = COST_WIDE / COST_BASE


@dataclass
class Setup:
    """売買の判断に使う値。どれも、その4時間足が確定した時点でわかるもの。"""

    trade_at: np.ndarray
    atr: np.ndarray
    trend: np.ndarray
    cross: np.ndarray
    rsi: np.ndarray


def prepare(m: Market, tf: str = "4h", ma: int = 200) -> Setup:
    high, low, close, at = make_bars(m, tf)
    _, _, day_close, day_at = make_bars(m, "1d")
    average = sma(day_close, ma)
    day_trend = np.where(np.isfinite(average), np.sign(day_close - average), 0)
    k = np.searchsorted(day_at, at, side="right") - 1  # 売買の時点で確定している最後の日足
    trend = np.where(k >= 0, day_trend[np.maximum(k, 0)], 0)
    macd = ema(close, 12) - ema(close, 26)
    above = np.sign(macd - ema(macd, 9))
    cross = np.where(above != np.r_[0, above[:-1]], above, 0)
    previous = np.r_[close[0], close[:-1]]
    true_range = np.maximum(high, previous) - np.minimum(low, previous)
    return Setup(at, wilder(true_range, 14), trend, cross, rsi(close))


def signal(s: Setup, use_trend: bool = True, use_rsi: bool = True) -> np.ndarray:
    """+1 買い、-1 売り、0 見送り。"""
    x = s.cross.copy()
    if use_trend:
        x = np.where(x == s.trend, x, 0)
    if use_rsi:
        x = np.where(((x > 0) & (s.rsi >= 70)) | ((x < 0) & (s.rsi <= 30)), 0, x)
    return x


def one_trade(m: Market, hour: np.ndarray, j: int, side: int, stop: float, reward: float) -> tuple[int, float]:
    """j 番目の1時間足の始値で入り、手じまいの足と価格を返す。stop は価格の幅。"""
    entry, n = m.open[j], len(m)
    bad, good = entry - side * stop, entry + side * stop * reward
    a = j
    while a < n:
        b = min(a + 240, n)
        worst = m.low[a:b] if side > 0 else m.high[a:b]
        best = m.high[a:b] if side > 0 else m.low[a:b]
        hit_stop, hit_goal = side * (worst - bad) <= 0, side * (best - good) >= 0
        hit = hit_stop | hit_goal
        if hit.any():
            i = int(hit.argmax())
            k = a + i
            if hit_stop[i]:
                gap = k > j and side * (m.open[k] - bad) < 0
                return k, m.open[k] if gap else bad
            return k, good
        a = b
    return n - 1, m.close[-1]


class Book:
    """同じ売買を何度も計算しないように、結果を覚えておく。"""

    def __init__(self, m: Market, s: Setup, stop: float = 2.0, reward: float = 2.0):
        self.m, self.s, self.stop, self.reward = m, s, stop, reward
        self.hour = m.index.hour.values
        self.swap = {1: np.r_[0, np.cumsum(m.swap_long)], -1: np.r_[0, np.cumsum(m.swap_short)]}
        self.memo: dict[tuple[int, int], tuple] = {}

    def result(self, i: int, side: int) -> tuple:
        """(手じまいの足, 手じまいの価格, 比率の損益, 損切り幅を1とした損益 R, 費用とスワップの前の R)"""
        if (i, side) not in self.memo:
            m, j = self.m, int(self.s.trade_at[i])
            width = self.stop * self.s.atr[i]
            k, price = one_trade(m, self.hour, j, side, width, self.reward)
            leave = m.half_cost * (WIDE_RATIO if self.hour[k] < FIRST_TRADE_HOUR else 1)
            gross = side * (price - m.open[j]) / m.open[j]
            net = gross - (m.half_cost + leave) / m.open[j] + self.swap[side][k] - self.swap[side][j]
            unit = width / m.open[j]
            self.memo[i, side] = (k, price, net, net / unit, gross / unit)
        return self.memo[i, side]

    def run(self, picks: np.ndarray, sides: np.ndarray) -> list[tuple]:
        """サインの順に売買する。持っている間のサインは見送る。"""
        out, free = [], -1
        for i, side in zip(picks.tolist(), sides.tolist()):
            j = int(self.s.trade_at[i])
            if j <= free or j >= len(self.m):
                continue
            r = self.result(i, side)
            out.append((i, side, j, *r))
            free = r[0]
        return out


COLS = ["bar", "side", "enter", "leave", "price", "net", "R", "gross_R"]


def trades(m: Market, s: Setup, x: np.ndarray, stop: float = 2.0, reward: float = 2.0) -> pd.DataFrame:
    picks = np.flatnonzero(x)
    return pd.DataFrame(Book(m, s, stop, reward).run(picks, x[picks].astype(int)), columns=COLS)


def daily_returns(m: Market, t: pd.DataFrame) -> pd.Series:
    """毎日の損益（比率）。持っている間は1時間ごとの始値で評価する。"""
    pnl = np.zeros(len(m))
    hour = m.index.hour.values
    for side, j, k, price in t[["side", "enter", "leave", "price"]].itertuples(index=False):
        marks = np.r_[m.open[j : k + 1], price]
        pnl[j : k + 1] += side * np.diff(marks) / m.open[j]
        pnl[j:k] += (m.swap_long if side > 0 else m.swap_short)[j:k]
        pnl[j] -= m.half_cost / m.open[j]
        pnl[k] -= m.half_cost * (WIDE_RATIO if hour[k] < FIRST_TRADE_HOUR else 1) / m.open[j]
    return to_daily(m, pnl)


def summary(m: Market, t: pd.DataFrame) -> dict:
    d = daily_returns(m, t)
    d = d[d.index >= m.index[int(t["enter"].iloc[0])].normalize()]
    equity = 100 * (1 + d).cumprod()
    years = (d.index[-1] - d.index[0]).days / 365.25
    win = t["R"] > 0
    return {
        "trades": len(t), "per_year": len(t) / years, "win_rate": win.mean() * 100,
        "breakeven": -t.loc[~win, "R"].mean() / (t.loc[win, "R"].mean() - t.loc[~win, "R"].mean()) * 100,
        "gross_R": t["gross_R"].mean(), "R": t["R"].mean(), "t_R": t["R"].mean() / t["R"].std(ddof=1) * len(t) ** 0.5,
        "annual": annual(d), "first_half": annual(d[d.index < SPLIT]), "second_half": annual(d[d.index >= SPLIT]), "t": t_stat(d.values),
        "max_drawdown": (equity / np.maximum.accumulate(np.r_[100, equity])[1:] - 1).min() * 100, "final": equity.iloc[-1],
    }


def rank_by_luck(book: Book, t: pd.DataFrame, x: np.ndarray, rng) -> dict:
    """(1) 方向の条件は同じで時刻だけ偶然、(2) 時刻は同じで売り買いだけ偶然。実際の平均 R の順位（%）。"""
    real, n_signal = t["R"].mean(), int((x != 0).sum())
    trend = book.s.trend
    able = np.flatnonzero((trend != 0) & (book.s.trade_at < len(book.m)))
    timing, coin = [], []
    for _ in range(RANDOM):
        p = np.sort(rng.choice(able, n_signal, replace=False))
        timing.append(np.mean([r[6] for r in book.run(p, trend[p].astype(int))]))
        p = np.flatnonzero(x)
        coin.append(np.mean([r[6] for r in book.run(p, rng.choice([-1, 1], len(p)))]))
    return {"timing_mean_R": np.mean(timing), "timing_percentile": np.mean(np.array(timing) < real) * 100,
            "coin_mean_R": np.mean(coin), "coin_percentile": np.mean(np.array(coin) < real) * 100}


def verify(markets: dict[str, Market]) -> bool:
    """売買ごとの損益の合計と毎日の損益の合計、途中までのデータで計算した場合との一致。"""
    ok = True
    print("\n(5) 計算の検査")
    for p, m in markets.items():
        s = prepare(m)
        t = trades(m, s, signal(s))
        ok &= check(f"{p} 売買の合計 = 毎日の合計（%）", t["net"].sum() * 100, daily_returns(m, t).sum() * 100, 1e-6)
        n = int(len(m) * 0.6)
        part = replace(m, index=m.index[:n], **{k: getattr(m, k)[:n] for k in ("open", "high", "low", "close", "swap_long", "swap_short")})
        s = prepare(part)
        early = trades(part, s, signal(s))
        early = early[early["leave"] < n - 1]
        same = (early[["side", "enter", "leave"]].values == t[["side", "enter", "leave"]].values[: len(early)]).all(axis=1).sum()
        ok &= check(f"{p} 先の60%だけで計算しても同じ売買", len(early), same, 0)
    return ok


def main() -> None:
    require_data()
    rng = np.random.default_rng(14)
    markets = {p: load_market(p) for p in PAIRS}
    rows, curves = [], {}
    for p, m in markets.items():
        s = prepare(m)
        x = signal(s)
        t = trades(m, s, x)
        luck = rank_by_luck(Book(m, s), t, x, rng)
        rows.append({"pair": p, **summary(m, t), **luck})
        d = daily_returns(m, t)
        curves[p] = 100 * (1 + d).cumprod()
        if p == "USDJPY":
            start = m.index[int(t["enter"].iloc[0])]
            main_trades = t.assign(time=m.index[t["enter"]], out=m.index[t["leave"]])
    r = pd.DataFrame(rows).set_index("pair")
    print("(1) 決めた規則の成績（費用・スワップ込み、100万円、借入なし）\n" + r.round(2).T.to_string())
    u = r.loc["USDJPY"]
    sd = main_trades["R"].std(ddof=1) / len(main_trades) ** 0.5
    print(f"\n  USDJPY：最初の売買 {start:%Y-%m-%d}、平均 {u['R']:+.3f}R、95%の範囲 {u['R'] - 1.96 * sd:+.3f}〜{u['R'] + 1.96 * sd:+.3f}R")
    for side, g in main_trades.groupby("side"):
        print(f"  {'買い' if side > 0 else '売り'}：{len(g)}回、勝率 {(g['R'] > 0).mean() * 100:.1f}%、平均 {g['R'].mean():+.3f}R")
    m = markets["USDJPY"]
    a = int(main_trades["enter"].iloc[0])
    hold = np.r_[m.open[a + 1 :], m.close[-1]] / m.open[a:] - 1 + m.swap_long[a:]
    hold_daily = pd.Series(hold, m.index[a:]).groupby(m.index[a:].normalize()).sum()
    curves["hold"] = 100 * (1 + hold_daily).cumprod()
    r.loc["USDJPY", "hold_final"] = curves["hold"].iloc[-1]
    r.to_csv(OUT / "v09_by_market.csv", float_format="%.4f")
    print(f"  同じ日からドルを買って持つだけ：{curves['hold'].iloc[-1]:.0f}万円")

    others = int((r.loc[[p for p in PAIRS if p != "USDJPY"], "annual"] > 0).sum())
    judge = [("A 平均がプラスで t が2以上", u["annual"] > 0 and u["t"] >= 2), ("B 前半と後半の両方でプラス", u["first_half"] > 0 and u["second_half"] > 0),
             ("C 偶然の時刻の上位5%", u["timing_percentile"] >= 95), (f"D ほかの3市場のうち2つ以上でプラス（{others}つ）", others >= 2)]
    print("\n(2) 先に決めた基準")
    for label, ok in judge:
        print(f"  {'合格' if ok else '不合格'}  {label}")
    pd.DataFrame(judge, columns=["criterion", "passed"]).to_csv(OUT / "v09_criteria.csv", index=False)

    parts = []
    for label, a1, a2 in (("MACDだけ", False, False), ("MACD＋RSI", False, True), ("MACD＋200日線", True, False), ("3つ全部（決めた規則）", True, True)):
        for p, mk in markets.items():
            s = prepare(mk)
            ready = s.trend != 0  # 200日線が計算できる期間にそろえる
            t = trades(mk, s, np.where(ready, signal(s, a1, a2), 0))
            parts.append({"rule": label, "pair": p, **{k: v for k, v in summary(mk, t).items() if k in ("trades", "win_rate", "R", "annual", "t", "final")}})
    q = pd.DataFrame(parts)
    q.to_csv(OUT / "v09_parts.csv", index=False, float_format="%.4f")
    print("\n(3) 部品を外した場合（参考）：年率 %\n" + q.pivot(index="rule", columns="pair", values="annual")[list(PAIRS)].loc[q["rule"].unique()].round(2).to_string())

    grid = []
    for p, mk in markets.items():
        for tf in ("1h", "4h"):
            for ma in (100, 200):
                s = prepare(mk, tf, ma)
                x = signal(s)
                for stop in (1.5, 2.0, 3.0):
                    for reward in (1.0, 2.0, 3.0):
                        v = summary(mk, trades(mk, s, x, stop, reward))
                        grid.append({"pair": p, "timeframe": tf, "ma": ma, "stop_atr": stop, "reward": reward, "trades": v["trades"], "R": v["R"], "annual": v["annual"], "t": v["t"]})
    g = pd.DataFrame(grid)
    g.to_csv(OUT / "v09_settings.csv", index=False, float_format="%.4f")
    c = g.groupby("pair", sort=False)["annual"].agg(positive=lambda v: int((v > 0).sum()), count="count", median="median", best="max", worst="min")
    c["t_max"] = g.groupby("pair")["t"].max()
    print("\n(4) 設定を変えた36通りずつ（参考。良いものを選ぶためではない）\n" + c.round(2).to_string())
    every = g.pivot_table(index=["timeframe", "ma", "stop_atr", "reward"], columns="pair", values="annual")
    print(f"  4市場すべてでプラスの設定：{int((every > 0).all(axis=1).sum())} / {len(every)}")

    fig, ax = plt.subplots(figsize=(10, 4.8))
    show = [("hold", "ドルを買って持つだけ", C_GRAY, 1.4), ("USDJPY", "USDJPY", C_BLUE, 2.4), ("EURUSD", "EURUSD", C_ORANGE, 1.2), ("EURJPY", "EURJPY", C_GREEN, 1.2), ("AUDUSD", "AUDUSD", "#8a6fb0", 1.2)]
    last = []
    for key, name, color, width in show:
        c0 = curves[key][curves[key].index >= start.normalize()]
        ax.plot(c0.index, c0, color=color, lw=width)
        last.append([c0.iloc[-1], name, color, c0.index[-1]])
    last.sort(key=lambda v: v[0])
    y = -1e9
    for value, name, color, when in last:
        y = max(value, y + 6)
        ax.annotate(f"{name} {value:.0f}万円", (when, value), (when + pd.Timedelta(days=80), y), va="center", fontsize=9.5, annotation_clip=False,
                    arrowprops={"arrowstyle": "-", "color": color, "lw": 0.8})
    ax.axhline(100, color="#999999", lw=0.8)
    ax.set(ylabel="万円", xlim=(start.normalize(), last[0][3]))
    ax.set_title("移動平均＋MACD＋RSI を1つの規則で売買した場合（100万円、費用・スワップ込み）", loc="left")
    save(fig, "v09_one_combination.png")
    sys.exit(0 if verify(markets) else 1)


if __name__ == "__main__":
    main()
