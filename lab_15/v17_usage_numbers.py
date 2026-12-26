"""v17: 「使い方」の記事とREADMEの数字を results/ のCSVと照合し、記事に載せたコードも動かす。

コードの確認だけは価格データを使う。ない場合は飛ばす。
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

import common as c

A, JA, EN = "記事", "README.ja", "README"
TEXT = {k: (c.HERE / p).read_text(encoding="utf-8") for k, p in ((A, "article/article_usage_qiita.ja.md"), (JA, "README.ja.md"), (EN, "README.md"))}
read = lambda f, **k: pd.read_csv(c.OUT / f"{f}.csv", **k)
v3, v4, v6 = read("v03_persistence").iloc[0], read("v04_decompose").iloc[0], read("v06_var")
v5 = read("v05_sizing").set_index("設定")
v11, siz = read("v11_forecast_methods", index_col=0), read("v11_sizing_by_method").set_index("方法")
v12, ex, v13, v14 = read("v12_stop_width"), read("v12_stop_width_extra"), read("v13_equal_risk"), read("v14_options").iloc[0]
yen, loss = read("v16_yen").iloc[0], read("v16_loss").iloc[0]
main = v5.loc["主：回帰予測、毎日判断"]


def pct(v: float, d: int = 0, sign: str = "") -> str:
    return f"{100 * v:{sign}.{d}f}%".replace("-", "−")


def num(v: float, d: int = 2, sign: str = "") -> str:
    return f"{v:{sign}.{d}f}".replace("-", "−")


items = []
add = lambda label, text, doc=A: items.append((doc, label, text))

# 導入と図1
add("対象の年数", f"約{int(main['年数'])}年分で調べる")
add("図1の最小と最大", f"静かな時期で約{yen['最小']:.2f}万円、最も荒れた時期で約{yen['最大']:.1f}万円")
assert yen["最大"] / yen["最小"] > 30
for a in (10, 20, 40, 60):
    add(f"年率{a}%の1日の値動き", f"| {a}% | 約{a / 252**0.5:.1f}万円 |")
# 3つの性質
add("続くか", f"リターンが{num(v3['リターン相関'])}、値動きの大きさが{num(v3['ボラ相関'], 2, '+')}でした")
for k, names in (("予測", ("小さい", "中くらい", "大きい")), ("外れ", ("予測より静かだった", "ほぼ予測どおり", "予測より荒れた"))):
    for name, x in zip(names, v4[f"{k} 低中高の平均リターン"].replace("-", "−").split(" / ")):
        add(f"{k}の群 {name}", f"| {name} | {x} |")
# 予測の方法
for name, key in {"直近5日の実績": 0, "直近21日の実績": 0, "直近63日の実績": 0, "直近252日の実績": 0, "直近ほど重くする平均（0.94）": 0, "回帰（5日・21日・63日を組み合わせる）": "回帰（これまでの主な方法）"}.items():
    x = v11[key or name]
    add(f"予測の方法 {name}", f"| {name} | " + " | ".join(num(x[m]) for m in ("米国株（市場全体）", "ドル円", "ビットコイン", "中央値")) + " |")
m8 = v11.drop("中央値")
gap = (m8["回帰（これまでの主な方法）"] - m8["直近21日の実績"]).median()
add("回帰と直近21日の差", f"差の中央値は{gap:.2f}で")
add("回帰と直近21日の差（判定の表）", f"外れた（差は{gap:.2f}）")
assert (m8["直近ほど重くする平均（0.94）"] > m8["直近21日の実績"]).all() and gap > 0.10
# 使い方1
for f, t in ((10, "100万円（上限）"), (20, "75万円"), (30, "50万円"), (60, "25万円")):
    assert round(100 * min(1, 15 / f)) == int(t.split("万")[0])
    add(f"早見表 {f}%", f"| {f}% | {t} |")
rng = lambda s: s.replace("%", "", 1)
add("1年の値動きの大きさ", f"| 1年ごとの値動きの大きさ | {rng(main['1年ボラ 固定'])} | {rng(main['1年ボラ 調整'])} |")
add("最大÷最小", f"| {main['最大÷最小 固定']:.1f}倍 | {main['最大÷最小 調整']:.1f}倍 |")
add("最悪1%の日", f"| 最悪1%の日の平均 | {pct(main['最悪1% 固定'], 1)} | {pct(main['最悪1% 調整'], 1)} |")
add("最大の下落幅", f"| 最大の下落幅 | {pct(main['最大下落 固定'])} | {pct(main['最大下落 調整'])} |")
span = f"{pct(main['区間下'], 1, '+')[:-1]}〜{pct(main['区間上'], 1, '+')}"
add("利益の差", f"差は年{pct(main['差（年率）'], 1, '+')}でした。ただし、95%の信頼区間は{span}です")
add("直近21日の実績の場合", f"最大と最小の比は{siz.loc['直近21日の実績', '最大÷最小 調整']:.1f}倍、利益の差は年{pct(siz.loc['直近21日の実績', '差（年率）'], 1, '+')}でした")
# 使い方2
add("20日に1日", f"| 1.65倍 | {pct(loss['1.65倍を超えた割合'], 1)} | 約{loss['20日に1日の倍率']:.1f}倍 |")
add("100日に1日", f"| 2.33倍 | {pct(loss['2.33倍を超えた割合'], 1)} | 約{loss['100日に1日の倍率']:.1f}倍 |")
assert loss["2.33倍を超えた割合"] > 0.02 and round(0.7 * loss["100日に1日の倍率"]) == 2
w = v6[(v6["市場"] == "米国株（市場全体）") & (v6["倍率"] == "過去の1%分位")]["21日間の最大"].to_list()
add("超過の集中", f"21日間に最大{w[0]}回も集中しました")
add("超過の集中（直近重視）", f"最大{w[1]}回に減りました")
# 使い方3
e = ex.iloc[0]
add("損切り 同じ幅", f"静かな時期が{pct(e['固定 当たり 静か'])}、荒れた時期が{pct(e['固定 当たり 荒れ'])}でした")
assert 2.7 < e["固定 当たり 荒れ"] / e["固定 当たり 静か"] < 3
add("損切り 直近21日", f"静かな時期が{pct(e['予測 当たり 静か'])}、荒れた時期が{pct(e['予測 当たり 荒れ'])}です")
for d in (0.4, 0.8):
    width = d * 5**0.5
    add(f"数量の例 {d}%", f"| {d}% | {width:.2f}% | 約{100 / width:.0f}万円 |")
p = v12[v12["設定"] == "主な設定"].set_index("市場")
for m, x in p.iterrows():
    add(f"4市場の表 {m}", f"| {m} | {pct(x['固定 当たり 静か'])} → {pct(x['固定 当たり 荒れ'])} | {pct(x['予測 当たり 静か'])} → {pct(x['予測 当たり 荒れ'])} | {x['予測 差の大きさの比']:.2f}倍 |")
q = p["予測 差の大きさの比"]
add("判定 ドル円", f"ドル円は{q.iloc[0]:.2f}倍で合格です")
add("判定 ほかの3市場", f"{q.iloc[1:].min():.2f}〜{q.iloc[1:].max():.2f}倍で")
assert q.iloc[0] <= 0.5 < q.iloc[1:].min()
h = 100 * ex["回帰 差"].abs()
add("回帰の偏り", f"ドル円で{h.iloc[0]:.0f}ポイント、ほかの3市場で{np.ceil(h.iloc[1:].max()):.0f}ポイント以内")
assert max(ex[f"{k} 損益"].abs().max() for k in ("固定", "予測", "回帰")) < 0.0003  # 平均損益はほぼゼロ
assert (p["日数"].between(4065, 4075)).all() and str(e["開始"])[:4] == "2013"
# 使い方4
g = v13[v13["設定"] == "主：3市場、直近63日"]
SAME, RISK = (g[g["持ち方"] == k].set_index("市場") for k in ("同じ金額", "予測に合わせる"))
Q, U, T = "NASDAQ100（QQQ）", "ドル円", "ビットコイン"
add("同じ金額のリスク", f"値動きの{pct(SAME.loc[T, 'リスクの割合'])}はビットコインから")
add("同じ金額のドル円", f"ドル円は{pct(SAME.loc[U, 'リスクの割合'])}しか")
add("平均の配分", f"QQQが{pct(RISK.loc[Q, '平均比率'])}、ドル円が{pct(RISK.loc[U, '平均比率'])}、ビットコインが{pct(RISK.loc[T, '平均比率'])}")
add("配分後のリスク", "リスクの割合は" + "、".join(pct(RISK.loc[k, "リスクの割合"]) for k in (Q, U, T)) + "にそろいます")
add("判定の表 配分", f"当たった（{pct(SAME['リスクの割合'].max())}から{pct(RISK['リスクの割合'].max())}）")
for name, k, s in (("全体の年率ボラティリティ", "全体の年率ボラ", ""), ("最悪1%の日の平均", "最悪1%の日", ""), ("平均リターン（年率）", "全体の年率平均", "+")):
    add(name, f"| {name} | {pct(SAME[k].iloc[0], 1, s)} | {pct(RISK[k].iloc[0], 1, s)} |")
assert all(round(x["全体の年率平均"].iloc[0] / x["全体の年率ボラ"].iloc[0], 1) == 1.3 for x in (SAME, RISK))
# 使い方5
add("期間数", f"1990〜2023年の{int(v14['期間数'])}期間")
for name, k in (("自分の予測（過去の値動きからの回帰）", "R2 予測"), ("VIX", "R2 VIX"), ("両方", "R2 両方")):
    add(f"説明できた割合 {name}", f"| {name} | {pct(v14[k])} |")
add("VIXと実際", f"VIXの平均は{v14['VIXの平均']:.1f}%、実際の値動きの平均は{v14['実際の平均']:.1f}%で、{pct(v14['売り手が勝った割合'])}の期間")
add("最悪の損失", f"約{v14['最悪は平均の何か月分']:.0f}か月分")
assert str(v14["最悪の期間の開始"])[:7] == "2020-03"
o = read("v16_options_groups")
assert (o[o["分け方"] == "予測"]["平均"] < 0).all() and (o[o["分け方"] == "外れ"]["平均"] > 0).tolist() == [False, False, True]
# 使えないこと
hi = v4["予測 低中高の平均リターン"].split(" / ")[2]
add("まとめの表 荒れ", f"荒れると予測した期間の平均リターンは{hi}で")
add("まとめの表 差", f"差は年{pct(main['差（年率）'], 1, '+')}だが、95%の信頼区間は{span}")
add("まとめの表 下落幅", f"最大の下落幅は{pct(main['最大下落 固定'])}から{pct(main['最大下落 調整'])}")
add("まとめの表 オプション", f"予測と買い手の損益の相関は{num(v14['買い手と予測できた分'], 2, '+')}")


# 日英のREADME
for doc in (JA, EN):
    ja = doc == JA
    for k in ("直近5日の実績", "直近21日の実績", "直近63日の実績", "直近252日の実績", "直近ほど重くする平均（0.94）", "回帰（これまでの主な方法）"):
        add(f"予測の方法 {k}", "| " + " | ".join(num(v11.loc[m, k], 2, "+") for m in v11.index) + " |", doc)
    add("予測の方法の差", f"{gap:.3f}", doc)
    for m, x in p.iterrows():
        add(f"損切り {m}", "| " + " | ".join(f"{pct(x[f'{r} 当たり 静か'])} → {pct(x[f'{r} 当たり 荒れ'])}" for r in ("固定", "予測")) + f" | {x['予測 差の大きさの比']:.2f} |", doc)
    for k in ("固定", "予測", "0.94", "回帰"):
        add(f"損切りの偏り {k}", "| " + " | ".join(num(100 * x, 0, "+") for x in ex[f"{k} 差"]) + " |", doc)
    for m in (Q, U, T):
        add(f"配分 {m}", f"| {pct(SAME.loc[m, 'リスクの割合'])} | {pct(RISK.loc[m, 'リスクの割合'])} | {pct(RISK.loc[m, '平均比率'])} |", doc)
    add("配分 リターン", f"{pct(SAME['全体の年率平均'].iloc[0], 1, '+')}{' から ' if ja else ' to '}{pct(RISK['全体の年率平均'].iloc[0], 1, '+')}", doc)
    add("オプション 予測できた分", num(v14["買い手と予測できた分"], 2, "+"), doc)
    add("オプション 外れた分", num(v14["買い手と外れた分"], 2, "+"), doc)
    add("オプション 説明力", f"{pct(v14['R2 予測'])}{'、VIX ' if ja else ', VIX '}{pct(v14['R2 VIX'])}{'、両方 ' if ja else ', both '}{pct(v14['R2 両方'])}", doc)

rows = [{"文書": d, "項目": a, "表記": b, "一致": b in TEXT[d]} for d, a, b in items]
for r in rows:
    print(f"  [{'OK ' if r['一致'] else 'NG '}] {r['文書']} {r['項目']}： {r['表記'].strip(' |')}")
t = pd.DataFrame(rows)
t.to_csv(c.OUT / "v17_usage_numbers.csv", index=False)
print(f"\n{int(t['一致'].sum())}/{len(t)} 項目が一致")
good = bool(t["一致"].all())

# 記事のコードを、そのまま動かす（QQQ、ドル円、ビットコインの終値）
from data import DATA, _fx_file, others  # noqa: E402

if not all(x.exists() for x in (DATA / "qqq_1d.csv", DATA / "btc-usd_1d.csv", DATA / "GDAXI.csv", *map(_fx_file, ("USDJPY", "EURUSD", "AUDUSD")))):
    print("価格データがないため、記事のコードの確認は飛ばす")
    raise SystemExit(0 if good else 1)
codes = [x for x in re.findall(r"```python\n(.*?)```", TEXT[A], re.S)]
level = pd.concat([(1 + s.r).cumprod().rename(s.key) for s in others() if s.key in ("qqq", "usdjpy", "btc")], axis=1, join="inner")
env = {"close": level["qqq"]}
exec(codes[1], env)
day, hold, ret = env["day"], env["hold"], env["ret"]
one = pd.Series(np.nan, ret.index)  # 1日ずつの素朴な計算
v = None
for t, x in ret.dropna().items():
    v = x * x if v is None else 0.94 * v + 0.06 * x * x
    one[t] = v**0.5
gap1 = (day - one).abs().max()
i = 1000
gap2 = abs(env["pnl"].iloc[i] - 1e6 * min(1, 0.15 / (one.iloc[i - 2] * 252**0.5)) * ret.iloc[i])
lossrate = (env["hold"].shift(1) * ret < -env["loss"].shift(1)).iloc[250:].mean()
env2 = {"year": level.pct_change().pow(2).ewm(alpha=0.06, adjust=False).mean().pow(0.5).iloc[63:] * 252**0.5}
exec(codes[2], env2)
gap3 = (env2["w"].sum(axis=1) - 1).abs().max()
ok = gap1 < 1e-12 and gap2 < 1e-6 and gap3 < 1e-12
print(f"記事のコード：{'[OK ]' if ok else '[NG ]'} 1日ずつの計算との差 {gap1:.0e}、損益の差 {gap2:.0e}円、配分の合計のずれ {gap3:.0e}")
print(f"  参考：QQQで「100日に1日の損失」を超えた割合 {lossrate:.1%}、保有額の範囲 {hold.iloc[63:].min() / 1e4:.0f}〜{hold.max() / 1e4:.0f}万円")
raise SystemExit(0 if ok and good else 1)
