"""v08: 記事の骨子に書いた数字を、results/ の正本CSVと照合する。（CSVだけで動く）"""
from __future__ import annotations

import sys

import pandas as pd

from common import OUT, check, read_summary

s = read_summary()
daily = s[s["timeframe"] == "1d"].pivot(index="method", columns="pair", values="final")
usdjpy = pd.read_csv(OUT / "v02_usdjpy_daily.csv", index_col="method")
market = pd.read_csv(OUT / "v03_by_market.csv", index_col="pair")
keep = pd.read_csv(OUT / "v04_persistence.csv", index_col="group")
keep_market = pd.read_csv(OUT / "v04_persistence_by_market.csv", index_col="pair")
win = pd.read_csv(OUT / "v05_win_rate_daily.csv", index_col="method")
cost = pd.read_csv(OUT / "v05_cost_by_timeframe.csv", index_col="timeframe")
coin = pd.read_csv(OUT / "v06_coin_flip.csv")
family = pd.read_csv(OUT / "v06_family_test.csv", index_col="family")
average = pd.read_csv(OUT / "v06_four_market_average.csv")
GC, GC25, MACD, RSI = "ゴールデンクロス 50/200", "ゴールデンクロス 25/75", "MACD 12/26/9", "RSI 30/70"
BB, ICHI, STO = "ボリンジャー逆張り 20/2σ", "一目均衡表 三役", "ストキャスティクス 14/3/3"


def one(method, tf, pair, col):
    return s[(s["method"] == method) & (s["timeframe"] == tf) & (s["pair"] == pair)][col].iloc[0]


# (章, 項目, 記事の値, 計算の値, 許す差)
items = [
    (1, "全部の数", 156, len(s), 0),
    (1, "資金が減った数", 123, (s["final"] < 100).sum(), 0),
    (1, "100万円の中央値", 78, s["final"].median(), 0.5),
    (3, "ドル円 ゴールデンクロス 50/200", 89, usdjpy.loc[GC, "final"], 0.5),
    (3, "ドル円 RSI", 73, usdjpy.loc[RSI, "final"], 0.5),
    (3, "ドル円 MACD", 66, usdjpy.loc[MACD, "final"], 0.5),
    (3, "ドル円 ゴールデンクロス 25/75", 140, daily.loc[GC25, "USDJPY"], 0.5),
    (3, "ドルを買って持つだけ", 185, usdjpy.loc["ドルを買って持つだけ", "final"], 0.5),
]
table = {GC: (89, 81, 85, 56), GC25: (140, 91, 86, 57), MACD: (66, 61, 63, 91), RSI: (73, 60, 40, 114), BB: (74, 106, 108, 117), ICHI: (96, 84, 87, 57)}
pairs = ("USDJPY", "EURUSD", "EURJPY", "AUDUSD")
items += [(4, f"{m} {p}", x, daily.loc[m, p], 0.5) for m, row in table.items() for p, x in zip(pairs, row)]
items += [(4, f"増えた数 {p}", x, market.loc[p, "grew"], 0) for p, x in zip(pairs, (15, 3, 10, 5))]
items += [(4, f"中央値 {p}", x, market.loc[p, "median_final"], 0.5) for p, x in zip(pairs, (92, 74, 81, 63))]
grew = s.assign(g=s["final"] > 100).groupby(["method", "timeframe"])["g"].sum()
items += [
    (4, "4市場すべてで増えた組み合わせ", 0, (grew == 4).sum(), 0),
    (4, "t > 1.96 の数", 0, (s["t"] > 1.96).sum(), 0),
    (4, "t < -1.96 の数", 24, (s["t"] < -1.96).sum(), 0),
    (4, "4市場平均でプラスの数", 3, (average["annual"] > 0).sum(), 0),
    (4, "4市場平均の最高（年率%）", 0.27, average["annual"].max(), 0.005),
    (5, "前半プラスの数", 51, keep.loc["前半プラス", "count"], 0),
    (5, "そのうち後半もプラス", 15, keep.loc["前半プラス", "second_half_positive"], 0),
    (5, "前半マイナスの数", 105, keep.loc["前半マイナス", "count"], 0),
    (5, "そのうち後半はプラス", 32, keep.loc["前半マイナス", "second_half_positive"], 0),
    (5, "前半の上位10：前半（年率%）", 3.8, keep.loc["前半の上位10", "first_half_annual"], 0.05),
    (5, "前半の上位10：後半（年率%）", -0.6, keep.loc["前半の上位10", "second_half_annual"], 0.05),
    (5, "AUDUSD の順位の相関", 0.68, keep_market.loc["AUDUSD", "rank_corr"], 0.005),
    (6, "勝率 50/200", 29, win.loc[GC, "win_rate"], 0.5), (6, "必要な勝率 50/200", 36, win.loc[GC, "breakeven_win_rate"], 0.5),
    (6, "勝率 MACD", 33, win.loc[MACD, "win_rate"], 0.5), (6, "必要な勝率 MACD", 35, win.loc[MACD, "breakeven_win_rate"], 0.5),
    (6, "勝率 RSI", 58, win.loc[RSI, "win_rate"], 0.5), (6, "必要な勝率 RSI", 70, win.loc[RSI, "breakeven_win_rate"], 0.5),
    (6, "コイン投げの中での順位の平均", 50, coin["coin_percentile"].mean(), 1),
    (6, "1時間足の年率%", -2.1, cost.loc["1h", "annual"], 0.05), (6, "日足の年率%", -1.0, cost.loc["1d", "annual"], 0.05),
    (6, "1時間足、広いスプレッドの年率%", -5.7, cost.loc["1h", "annual_wide_spread"], 0.05),
    (7, "AUDUSD 4時間足ストキャスティクス", 183, one(STO, "4h", "AUDUSD", "final"), 0.5),
    (7, "USDJPY の最良の形の t", 1.98, family.loc["USDJPY（39通り）", "t"], 0.01),
    (7, "その形が運だけで出る確率", 0.42, family.loc["USDJPY（39通り）", "p_value"], 0.02),
]
print("記事の数字と正本CSVの照合")
ok = [check(f"第{c}章 {label}", want, float(got), tol) for c, label, want, got, tol in items]
pd.DataFrame([{"chapter": c, "item": label, "article": want, "computed": round(float(got), 4), "ok": k} for (c, label, want, got, _), k in zip(items, ok)]).to_csv(OUT / "v08_article_numbers.csv", index=False)
print(f"\n{sum(ok)} / {len(ok)} 項目が一致")
sys.exit(0 if all(ok) else 1)
