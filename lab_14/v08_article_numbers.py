"""v08: 記事に書いた数字を、results/ の正本CSVと照合する。（CSVだけで動く）"""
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
TREND = "ボリンジャー順張り 20/2σ"
items += [
    (1, "売買の回数", 274038, s["trades"].sum(), 0),
    (3, "ドル円 50/200 の最高額", 130, usdjpy.loc[GC, "peak"], 0.5), (3, "ドル円 50/200 の売買回数", 24, usdjpy.loc[GC, "trades"], 0),
    (4, "3市場で増えた組み合わせの数", 1, (grew == 3).sum(), 0),
    (5, "割合：前半プラス→後半プラス（%）", 29, 100 * keep.loc["前半プラス", "second_half_positive"] / keep.loc["前半プラス", "count"], 0.5),
    (5, "割合：前半マイナス→後半プラス（%）", 30, 100 * keep.loc["前半マイナス", "second_half_positive"] / keep.loc["前半マイナス", "count"], 0.5),
    (5, "前半の上位10のうち後半もプラス", 3, (s.nlargest(10, "annual_2010_2017")["annual_2018_2026"] > 0).sum(), 0),
    (6, "費用とスワップの前の平均（年率%）", 0.01, s["annual_before_all"].mean(), 0.005), (6, "スワップを引いた平均（年率%）", -0.78, s["annual_before_spread"].mean(), 0.005),
    (6, "スプレッドも引いた平均（年率%）", -1.41, s["annual"].mean(), 0.005),
    (6, "スワップの後にプラスの数", 51, (s["annual_before_spread"] > 0).sum(), 0),
    (6, "費用の前にプラスの数", 76, (s["annual_before_all"] > 0).sum(), 0), (6, "費用の後もプラスの数", 38, (s["annual"] > 0).sum(), 0),
]
for tf, row in {"1h": (253, 0.2, -0.6, -2.1, -5.7), "4h": (64, 0.0, -0.8, -1.2, -2.1), "1d": (11, -0.2, -0.9, -1.0, -1.2)}.items():
    cols = ("trades_per_year", "annual_before_all", "annual_before_spread", "annual", "annual_wide_spread")
    items += [(6, f"{tf} {c}", x, cost.loc[tf, c], 0.5 if c == "trades_per_year" else 0.05) for c, x in zip(cols, row)]
items += [
    (6, "50/200 平均利益%", 7.4, win.loc[GC, "avg_win"], 0.05), (6, "50/200 平均損失%", 3.9, win.loc[GC, "avg_loss"], 0.05),
    (6, "RSI 平均利益%", 3.3, win.loc[RSI, "avg_win"], 0.05), (6, "RSI 平均損失%", 7.7, win.loc[RSI, "avg_loss"], 0.05),
    (7, "AUDUSD 4時間足ストキャスティクスの年率%", 4.3, one(STO, "4h", "AUDUSD", "annual"), 0.05), (7, "同 t", 1.76, one(STO, "4h", "AUDUSD", "t"), 0.005),
    (7, "同 前半の年率%", 5.2, one(STO, "4h", "AUDUSD", "annual_2010_2017"), 0.05), (7, "同 後半の年率%", 3.5, one(STO, "4h", "AUDUSD", "annual_2018_2026"), 0.05),
    *[(7, f"同じ手法 {p}", x, one(STO, "4h", p, "final"), 0.5) for p, x in zip(pairs[:3], (68, 71, 78))],
    *[(7, f"ボリンジャー順張り1時間足 {p}", x, one(TREND, "1h", p, "final"), 0.5) for p, x in zip(pairs, (158, 49, 117, 44))],
    (7, "ドル円の順張り1時間足の年率%", 3.1, one(TREND, "1h", "USDJPY", "annual"), 0.05), (7, "同 t（日次）", 1.93, one(TREND, "1h", "USDJPY", "t"), 0.005),
    (7, "156通りの中で運だけで出る確率", 0.84, family.loc["全部（156通り）", "p_value"], 0.02),
    (7, "AUDUSD の最良が運だけで出る確率", 0.61, family.loc["AUDUSD（39通り）", "p_value"], 0.02),
    (7, "コイン投げの上位2.5%に入った数", 6, (coin["coin_percentile"] > 97.5).sum(), 0),
    (7, "ボリンジャー逆張り日足の4市場平均（年率%）", 0.2, win.loc[BB, "annual"], 0.05),
]
combo = pd.read_csv(OUT / "v09_by_market.csv", index_col="pair")
part = pd.read_csv(OUT / "v09_parts.csv").groupby("rule")["annual"].mean()
setting = pd.read_csv(OUT / "v09_settings.csv").pivot_table(index=["timeframe", "ma", "stop_atr", "reward"], columns="pair", values="annual")
passed = pd.read_csv(OUT / "v09_criteria.csv")["passed"]
for label, col, values, tol in (("100万円の結果", "final", (101, 111, 87, 57), 0.5), ("年率%", "annual", (0.2, 0.8, -0.7, -3.4), 0.05), ("t", "t", (0.2, 0.6, -0.4, -2.0), 0.05)):
    items += [("組み合わせ", f"{label} {p}", x, combo.loc[p, col], tol) for p, x in zip(pairs, values)]
items += [
    ("組み合わせ", "ドル円の売買回数", 508, combo.loc["USDJPY", "trades"], 0), ("組み合わせ", "勝率%", 34.4, combo.loc["USDJPY", "win_rate"], 0.05),
    ("組み合わせ", "必要な勝率%", 34.3, combo.loc["USDJPY", "breakeven"], 0.05), ("組み合わせ", "ドルを買って持つだけ", 208, combo.loc["USDJPY", "hold_final"], 0.5),
    ("組み合わせ", "偶然の時刻と比べた順位（上位%）", 29, 100 - combo.loc["USDJPY", "timing_percentile"], 0.5), ("組み合わせ", "合格した基準の数", 0, passed.sum(), 0),
    ("組み合わせ", "MACDだけ 4市場平均%", -1.7, part["MACDだけ"], 0.05), ("組み合わせ", "MACD＋200日線 4市場平均%", -0.8, part["MACD＋200日線"], 0.05),
    ("組み合わせ", "3つ全部 4市場平均%", -0.7, part["3つ全部（決めた規則）"], 0.05), ("組み合わせ", "試した設定の数", 36, len(setting), 0),
    ("組み合わせ", "4市場すべてでプラスの設定", 0, (setting > 0).all(axis=1).sum(), 0),
]
for m, gain, loss in ((RSI, 190, 320), (GC, 220, 280)):  # 図解の面積（100回あたりの合計、約）
    r = win.loc[m]
    items += [("図解", f"{m} 利益の合計%", gain, r["win_rate"] * r["avg_win"], 5), ("図解", f"{m} 損失の合計%", loss, (100 - r["win_rate"]) * r["avg_loss"], 5)]
edge = pd.read_csv(OUT / "v10_edge_per_trade.csv", index_col="timeframe")
overlap = pd.read_csv(OUT / "v10_overlap.csv")["effective"]
ratio = pd.read_csv(OUT / "v10_reward_ratio.csv")
power = pd.read_csv(OUT / "v10_predictability.csv")
month = power[power["days"] == 20].set_index("pair")
for tf, row in {"1h": (0.65, 0.011, 1.7, -0.1), "4h": (1.27, 0.029, 2.3, 0.1), "1d": (3.03, 0.148, 4.9, -1.8)}.items():
    items += [("考察", f"{tf} {c}", x, edge.loc[tf, c], tol) for c, x, tol in zip(("move", "cost", "needed", "actual"), row, (0.005, 0.0005, 0.05, 0.05))]
for reward, win_rate, walk, year in ((0.5, 65.3, 66.7, -0.5), (1, 50.1, 50.0, -0.5), (2, 34.4, 33.3, 0.2), (3, 27.2, 25.0, 0.4), (4, 22.5, 20.0, 1.0)):
    r = ratio[(ratio["pair"] == "USDJPY") & (ratio["reward"] == reward)].iloc[0]
    items += [("考察", f"利確{reward:g}倍 {c}", x, r[c], 0.05) for c, x in (("win_rate", win_rate), ("random_walk", walk), ("annual", year))]
four = ratio.groupby("reward")["annual"].mean()
items += [
    ("考察", "費用前の損益で |t| > 1.96 の足の数", 0, (edge["t_before_cost"].abs() > 1.96).sum(), 0),
    ("考察", "13手法の実質の数（最小、3〜4個分）", 3, overlap.min(), 0.5), ("考察", "13手法の実質の数（最大、3〜4個分）", 4, overlap.max(), 0.5),
    ("考察", "利確4倍 4市場平均の年率%", -1.0, four[4.0], 0.05), ("考察", "4市場平均が最も悪い利確の幅", 4, four.idxmin(), 0),
    ("考察", "ドル円の年率の値動き%", 9, month.loc["USDJPY", "annual_vol"], 0.5), ("考察", "年1%を確かめる年数", 350, month.loc["USDJPY", "years_for_1pct"], 5),
    ("クオンツ", "方向の相関 ドル円", 0.04, month.loc["USDJPY", "direction_corr"], 0.005), ("クオンツ", "方向の相関 最小", -0.06, month["direction_corr"].min(), 0.005),
    ("クオンツ", "方向の相関 最大", 0.04, month["direction_corr"].max(), 0.005), ("クオンツ", "偶然の範囲", 0.14, month.loc["USDJPY", "noise_95"], 0.005),
    ("クオンツ", "大きさの相関 ドル円", 0.51, month.loc["USDJPY", "size_corr"], 0.005), ("クオンツ", "大きさの相関 最小", 0.46, month["size_corr"].min(), 0.005),
    ("クオンツ", "大きさの相関 最大", 0.63, month["size_corr"].max(), 0.005),
]
print("記事の数字と正本CSVの照合")
ok = [check(f"第{c}章 {label}" if isinstance(c, int) else f"{c} {label}", want, float(got), tol) for c, label, want, got, tol in items]
pd.DataFrame([{"chapter": c, "item": label, "article": want, "computed": round(float(got), 4), "ok": k} for (c, label, want, got, _), k in zip(items, ok)]).to_csv(OUT / "v08_article_numbers.csv", index=False)
print(f"\n{sum(ok)} / {len(ok)} 項目が一致")
sys.exit(0 if all(ok) else 1)
