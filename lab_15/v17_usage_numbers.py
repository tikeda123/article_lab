"""v17: 「使い方」の記事とREADMEの数字を results/ のCSVと照合し、図3と図7の数字を別の書き方で計算し直す。

計算し直す部分だけは、French Data Library のファイルを使う。ない場合は飛ばす。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import common as c

A, JA, EN = "記事", "README.ja", "README"
TEXT = {k: (c.HERE / p).read_text(encoding="utf-8") for k, p in ((A, "article/article_usage_qiita.ja.md"), (JA, "README.ja.md"), (EN, "README.md"))}
read = lambda f, **k: pd.read_csv(c.OUT / f"{f}.csv", **k)
v3 = read("v03_persistence").iloc[0]
v5 = read("v05_sizing").set_index("設定")
v11 = read("v11_forecast_methods", index_col=0)
v12, ex, v13, v14 = read("v12_stop_width"), read("v12_stop_width_extra"), read("v13_equal_risk"), read("v14_options").iloc[0]
yen = read("v16_yen").iloc[0]
gr, new = read("v16_growth"), read("v16_since1990").iloc[0]
main, long = v5.loc["回帰予測（1990年〜）"], v5.loc["主：回帰予測、毎日判断"]  # 記事の比較は1990年から。1931年からの結果は条件の欄に書く


def pct(v: float, d: int = 0, sign: str = "") -> str:
    return f"{100 * v:{sign}.{d}f}%".replace("-", "−")


def num(v: float, d: int = 2, sign: str = "") -> str:
    return f"{v:{sign}.{d}f}".replace("-", "−")


items = []
add = lambda label, text, doc=A: items.append((doc, label, text))

# 予測できること、できないこと
add("続くか", f"の相関は{num(new['リターン相関'])}、値動きの大きさの相関は{num(new['ボラ相関'], 2, '+')}でした")
assert new["リターン相関 偶然の下"] < new["リターン相関"] < new["リターン相関 偶然の上"]
for name in ("小さい", "中くらい", "大きい"):
    add(f"予測の群 {name}", f"| {name} | {pct(new[f'予測 {name}'], 1, '+')} |")
add("1928年からの相関", f"リターンが{num(v3['リターン相関'])}、値動きの大きさが{num(v3['ボラ相関'], 2, '+')}でした")
add("図4の最小と最大", f"静かな時期は約{yen['最小']:.2f}万円、最も荒れた時期は約{yen['最大']:.1f}万円")
assert 20 < yen["最大"] / yen["最小"] < 30 and str(yen["最小の日"]) > "1990"
add("今日からできること", f"真ん中の値）は約{yen['中央']:.2f}万円でしたが、最も荒れた時期は約{yen['最大']:.1f}万円で、約{yen['最大'] / yen['中央']:.0f}倍でした")
# 1 持つ量
add("年率15%の1日分", f"1日ではおよそ{15 / 252**0.5:.1f}%")
for f, t in ((10, "100万円（上限）"), (20, "75万円"), (30, "50万円"), (60, "25万円")):
    assert round(100 * min(1, 15 / f)) == int(t.split("万")[0])
    add(f"早見表 {f}%", f"| {f}% | {t} |")
rng = lambda s: s.replace("%", "", 1)
add("対象の年数", f"米国株の1990〜2025年、約{main['年数']:.0f}年分")
add("1年の値動きの大きさ", f"固定して持つと{rng(main['1年ボラ 固定'])}、予測に合わせると{rng(main['1年ボラ 調整'])}でした")
add("最大÷最小", f"{main['最大÷最小 固定']:.1f}倍から{main['最大÷最小 調整']:.1f}倍に縮まって")
span = f"{pct(main['区間下'], 1, '+')[:-1]}〜{pct(main['区間上'], 1, '+')}"
add("利益の差の区間", f"1年あたりの差は{pct(main['差（年率）'], 1, '+')}で、95%信頼区間（データの偶然で結果がぶれる幅の目安）は{span}です。約{main['年数']:.0f}年分でも")
span = f"{pct(long['区間下'], 1, '+')[:-1]}〜{pct(long['区間上'], 1, '+')}"
add("1931年からの結果", f"{long['最大÷最小 固定']:.1f}倍から{long['最大÷最小 調整']:.1f}倍に縮み、利益の差は年{pct(long['差（年率）'], 1, '+')}（95%信頼区間は{span}）")
add("1931年からの年数", f"1931年からの約{int(long['年数'])}年分")
# 1の続き：資産の伸びとシャープレシオ
rec = read("v16_recover").set_index("持ち方")
for _, x in gr.iterrows():
    add(f"資産の伸びの表 {x['持ち方']}", f"| {x['持ち方']} | 約{round(x['100万円が（万円）'], -1):,.0f}万円 | {pct(x['最大の下落幅'])} | {pct(rec.loc[x['持ち方'], 'MaxDDから戻すのに必要な上昇'], 0, '+')} | {num(x['シャープ'])} |")
adj, fix, full = (x for _, x in gr.iterrows())
ra, _, rb = (x for _, x in rec.iterrows())
up = "MaxDDから戻すのに必要な上昇"
need = [f"{100 * v / (100 - v):.0f}%" for v in (10, 50, 80)]
add("戻すのに必要な上昇", f"10%減っただけなら、{need[0]}上がれば戻ります。しかし、50%減ると{need[1]}、80%減ると{need[2]}の上昇が必要")
top, low, back = (pd.Timestamp(rb[f"2007年からの下落 {k}"]) for k in ("最高額の日", "底の日", "戻った日"))
left = 100 * (1 + full["2007〜2009年の下落幅"])
add("図1 底まで", f"{top.year}年{top.month}月に100万円だった資産は、{low.year}年{low.month}月に約{left:.0f}万円まで減りました")
add("図1 残った額", f"残った約{left:.0f}万円が2倍以上に増えなければ")
assert 2 < 100 / left < 2.5
add("図1 戻った月", f"実際に戻ったのは{back.year}年{back.month}月で、底から約{(back - low).days / 365.25:.0f}年後")
add("図1 戻るまで", f"最高額から数えると約{rb['2007年からの下落 年数']:.1f}年")
add("戻すのに必要な上昇の変化", f"必要な上昇も、{pct(rb[up], 0, '+')}から{pct(ra[up], 0, '+')}に下がります")
add("複利で削られる分", f"年{pct(-rb['複利の目減り'], 1)}から{pct(-ra['複利の目減り'], 1)}に減りました")
add("平均の利益の変化", f"年{pct(rb['平均の利益'], 1)}から{pct(ra['平均の利益'], 1)}に減りました")
assert str(adj["開始"])[:4] == "1990" and full["100万円が（万円）"] > adj["100万円が（万円）"]
add("株100%とのMaxDDの差", f"株100%のままの{pct(full['最大の下落幅'])}から、{pct(adj['最大の下落幅'])}に小さく")
add("固定保有との差", f"固定保有より約{10 * (adj['100万円が（万円）'] / fix['100万円が（万円）'] - 1):.0f}割多く")
add("金融危機から戻るまで", f"戻るまでの年数も{ra['2007年からの下落 年数']:.1f}年でした（株100%は{rb['2007年からの下落 年数']:.1f}年）")
assert str(new["ITバブル 最高額の日"])[:4] == "2000" and str(new["ITバブル 底の日"])[:4] == "2002" and adj["2000〜2003年の下落幅"] == adj["最大の下落幅"]
add("ITバブル崩壊から戻るまで", f"戻るまで{ra['2000年からの下落 年数']:.1f}年かかりました（株100%は{rb['2000年からの下落 年数']:.1f}年）")
for when, col, at in (("2002年10月（ITバブル崩壊）", "2000〜2003年の下落幅", "2000年"), ("2009年3月（金融危機）", "2007〜2009年の下落幅", "2007年")):
    y, m = when.split("月")[0].split("年")
    assert all(str(d).startswith(f"{y}-{int(m):02d}") for d in rec[f"{at}からの下落 底の日"])
left3 = {k: [f"約{100 * (1 + x[k]):.0f}万円" for x in (full, adj, fix)] for k in ("2007〜2009年の下落幅", "2000〜2003年の下落幅")}
(a7, b7, f7), (a0, b0, f0) = left3.values()
add("底で売った場合 2009年3月", f"2009年3月の底で売った場合、手元に残るのは、株100%のままなら{a7}、予測に応じて変えていれば{b7}でした")
add("底で売った場合 2002年10月", f"2002年10月の底では、{a0}と{b0}で、差は小さく")
add("底で売った場合 固定保有", f"固定保有（株77%）では、それぞれ{f7}と{f0}です")
add("ITバブル崩壊の比率", f"株の比率は平均{pct(new['ITバブルの平均比率'])}で、あまり減って")
add("固定保有の比率", f"固定保有の{pct(new['固定の比率'])}は、全期間の増減の大きさが同じになるように")
add("1997年の急落の日の比率", f"1997年10月27日の急落の日、株の比率は{pct(new['1997年10月27日の比率'])}のまま")
# 1の効果の表
man = lambda x: f"約{round(x['100万円が（万円）'], -1):,.0f}万円"
assert main["最大÷最小 調整"] <= (1 - c.RISK_CUT) * main["最大÷最小 固定"]  # 計算の前に決めた「効果が出た」の基準
assert main["区間下"] < 0 < main["区間上"] and adj["シャープ"] > fix["シャープ"]  # 「偶然かもしれない」「増えるとは言えない」
tail = read("v16_tails")
ta, tf, tb = (x for _, x in tail.iterrows())
worst = [pct(x["最も減った日の損益"], 1) for x in (tb, ta, tf)]
add("最も減った日の比較", f"最も減った日も、{worst[0]}から{worst[1]}に小さくなっています（固定保有は{worst[2]}）")
add("大きく増えた日", f"極端に増える日も、{tb['3%超増えた日']}日から{ta['3%超増えた日']}日に減りました")
assert 2 * ta["3%超減った日"] < tb["3%超減った日"]  # 半分以下
assert tf["3%超減った日"] - ta["3%超減った日"] < tf["3%超増えた日"] - ta["3%超増えた日"]
assert all(ta[f"{v}%超{k}日"] < tb[f"{v}%超{k}日"] for v in (2, 3, 4, 5) for k in ("減った", "増えた"))
assert round(ta["日数"], -3) == 9000 and str(ta["最も減った日"]) == "1997-10-27"
add("効果の表 極端に減った日", f"（1日に3%を超えて減った日） | {tb['3%超減った日']}日 | {ta['3%超減った日']}日 |")
add("冒頭 持ち続けた場合", f"100万円だった資産が約{left:.0f}万円まで減り、元の額に戻るまで約{rb['2007年からの下落 年数']:.1f}年かかった時期")
assert abs(full["最大の下落幅"] - full["2007〜2009年の下落幅"]) < 1e-12  # 最大の下落は2007年からのもの
add("冒頭 MaxDDの変化", f"MaxDDは{pct(full['最大の下落幅'])}から{pct(adj['最大の下落幅'])}に、1日に3%を超えて減った日は{tb['3%超減った日']}日から{ta['3%超減った日']}日に")
add("最も減った日", f"資産は{-100 * ta['最も減った日の損益']:.1f}%減り、約{main['年数']:.0f}年で最も大きく減った日")
add("効果の表 MaxDD", f"| **MaxDDを小さくする** | {pct(full['最大の下落幅'])} | {pct(adj['最大の下落幅'])} |")
add("効果の表 戻るまで", f"（2007年からの下落） | {rb['2007年からの下落 年数']:.1f}年 | {ra['2007年からの下落 年数']:.1f}年 |")
add("効果の表 2000年から", f"2000年からの下落では、{rb['2000年からの下落 年数']:.1f}年が{ra['2000年からの下落 年数']:.1f}年に")
add("効果の表 シャープレシオ", f"を上げる | {num(full['シャープ'])} | {num(adj['シャープ'])} |")
add("効果の表 利益", f"（1990年の100万円が） | {man(full)} | {man(adj)} |")
# 2 配分
g = v13[v13["設定"] == "主：3市場、直近63日"]
SAME, RISK = (g[g["持ち方"] == k].set_index("市場") for k in ("同じ金額", "予測に合わせる"))
Q, U, T = "NASDAQ100（QQQ）", "ドル円", "ビットコイン"
add("同じ金額のリスク", f"資産の増減の{pct(SAME.loc[T, 'リスクの割合'])}はビットコインから")
add("平均の配分", f"QQQが{pct(RISK.loc[Q, '平均比率'])}、ドル円が{pct(RISK.loc[U, '平均比率'])}、ビットコインが{pct(RISK.loc[T, '平均比率'])}")
add("配分後のリスク", "資産の増減に占める割合は" + "、".join(pct(RISK.loc[k, "リスクの割合"]) for k in (Q, U, T)) + "となり、3分の1ずつに近づきました")
add("配分のリターン", f"年{pct(SAME['全体の年率平均'].iloc[0], 1, '+')}から{pct(RISK['全体の年率平均'].iloc[0], 1, '+')}に下がって")
assert all(round(x["全体の年率平均"].iloc[0] / x["全体の年率ボラ"].iloc[0], 1) == 1.3 for x in (SAME, RISK))
add("配分のMaxDD", f"MaxDDは、{pct(SAME['MaxDD'].iloc[0])}から{pct(RISK['MaxDD'].iloc[0])}に小さく")
o = v13[v13["設定"].str.startswith("3市場") & (v13["持ち方"] == "予測に合わせる")]["MaxDD"]
add("配分のMaxDD ほかの設定", f"{pct(o.max())[:-1]}〜{pct(o.min())}でした")
add("判定の表 配分", f"当たった（{pct(SAME['リスクの割合'].max())}から{pct(RISK['リスクの割合'].max())}）")
# 損切り幅（記事では結果を1文だけ書く。くわしい結果はREADMEにある）
p = v12[v12["設定"] == "主な設定"].set_index("市場")
q = p["予測 差の大きさの比"]
assert q.iloc[0] <= 0.5 < q.iloc[1:].min()
add("損切り幅の予想", f"{len(q)}市場のうち{int((q > 0.5).sum())}市場で外れました")
assert max(ex[f"{k} 損益"].abs().max() for k in ("固定", "予測", "回帰")) < 0.0003  # 平均損益はほぼゼロ
assert str(ex["開始"].iloc[0])[:4] == "2013"
# 限界と条件
add("予測より荒れた期間", f"平均リターンは{pct(new['予測より荒れた'], 1)}でした")
assert pct(main["最大下落 固定"]) == pct(main["最大下落 調整"])
add("短期金利を除いた最大の下落幅", f"MaxDDは、固定保有も保有量を変えた場合も約{pct(main['最大下落 固定'])}です")
m8 = v11.drop("中央値")
gap = (m8["回帰（これまでの主な方法）"] - m8["直近21日の実績"]).median()
add("予測の方法の差", f"差は{gap:.2f}で、回帰のほうが正確")
assert gap > 0.10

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
    dd = [pct(x["MaxDD"].iloc[0]) for x in (SAME, RISK)] + [pct(o.max()), pct(o.min())]
    add("配分 MaxDD", "同じ金額ずつの {} に対して {} だった（結果を見た後に加えた計算。3市場のほかの設定では {} 〜 {}）".format(*dd) if ja else "from {} to {} (added after seeing the results; {} to {} with the other three-market settings)".format(*dd), doc)
    add("オプション 予測できた分", num(v14["買い手と予測できた分"], 2, "+"), doc)
    add("オプション 外れた分", num(v14["買い手と外れた分"], 2, "+"), doc)
    add("オプション 説明力", f"{pct(v14['R2 予測'])}{'、VIX ' if ja else ', VIX '}{pct(v14['R2 VIX'])}{'、両方 ' if ja else ', both '}{pct(v14['R2 両方'])}", doc)
    for (_, x), name in zip(gr.iterrows(), (("予測に応じて保有量を変える", "固定保有（株77%）", "株100%のまま（参考）") if ja else ("Adjusted to the forecast", "Constant holding (77% stocks)", "100% stocks (for reference)"))):
        add(f"1990年から {name}", f"| {name} | {round(x['100万円が（万円）'], -1) / 100:.1f} | {pct(x['最大の下落幅'])} | {pct(rec.loc[x['持ち方'], up], 0, '+')} | {num(x['シャープ'])} |", doc)
        d, e = tail.set_index("持ち方").loc[x["持ち方"]], rec.loc[x["持ち方"]]
        add(f"大きく動いた日と戻るまで {name}", f"| {name} | {d['3%超減った日']} | {d['3%超増えた日']} | {pct(d['最も減った日の損益'], 1)} | {e['2000年からの下落 年数']:.1f} | {e['2007年からの下落 年数']:.1f} |", doc)
    lo, hi = pct(main["区間下"], 1, "+"), pct(main["区間上"], 1, "+")
    add("1990年から 利益の差", f"年 {pct(main['差（年率）'], 1, '+')}（95%区間 {lo} 〜 {hi}）" if ja else f"{pct(main['差（年率）'], 1, '+')} a year (95% interval {lo} to {hi})", doc)
    add("1990年から 増減の大きさ", f"{main['最大÷最小 固定']:.1f}倍から{main['最大÷最小 調整']:.1f}倍" if ja else f"from {main['最大÷最小 固定']:.1f} times to {main['最大÷最小 調整']:.1f} times", doc)

for doc, text in ((JA, "株100%のままの{} に対して {}"), (EN, "from {} with 100% stocks to {}")):
    add("1990年から MaxDDの変化", text.format(pct(full["最大の下落幅"]), pct(adj["最大の下落幅"])), doc)

rows = [{"文書": d, "項目": a, "表記": b, "一致": b in TEXT[d]} for d, a, b in items]
for r in rows:
    print(f"  [{'OK ' if r['一致'] else 'NG '}] {r['文書']} {r['項目']}： {r['表記'].strip(' |')}")
t = pd.DataFrame(rows)
t.to_csv(c.OUT / "v17_usage_numbers.csv", index=False)
print(f"\n{int(t['一致'].sum())}/{len(t)} 項目が一致")
good = bool(t["一致"].all())

# 図3と図7の数字を、engine.py を使わない v08 の1日ずつの計算から求め直す
from data import FF, us_market  # noqa: E402

if not FF.exists():
    print("価格データがないため、図3と図7の計算し直しは飛ばす")
    raise SystemExit(0 if good else 1)

from v08_recalc import forecast_and_sizing  # noqa: E402

us = us_market()
first = int(us.r.index.searchsorted(pd.Timestamp("1990-01-02")))
miss, ret, pnl, fixed, pred = forecast_and_sizing(us, first)[4]
days = us.r.index[first + 2:]
rate = {}
for line in open(FF, encoding="utf-8"):
    cell = [x.strip() for x in line.split(",")]
    if len(cell) == 5 and len(cell[0]) == 8 and cell[0].isdigit():
        rate[cell[0]] = float(cell[4]) / 100
rf = [rate[d.strftime("%Y%m%d")] for d in days]
crisis = np.array([(2008, 9) <= (d.year, d.month) <= (2009, 3) for d in days])
diff = []
for (_, g), x in zip(gr.iterrows(), (pnl, fixed, us.r.to_numpy()[first + 2:])):
    money = top = 100.0
    low = 0.0
    count = {(v, s): 0 for v in (2, 3, 4, 5) for s in (-1, 1)}
    for a, b in zip(x, rf):
        for v, s in count:
            count[v, s] += s * (a + b) > v / 100
        money *= 1 + a + b
        top = max(top, money)
        low = min(low, money / top - 1)
    v, high, since, spell = 1.0, 1.0, days[0], []  # 下落の始まりと、戻るまでの年数
    for t, a, b in zip(days, x, rf):
        v *= 1 + a + b
        if v >= high:
            spell.append((since, t))
            high, since = v, t
    e, span = rec.loc[g["持ち方"]], (days[-1] - days[0]).days / 365.25
    for name, y0, y1 in (("2000年", 2000, 2000), ("2007年", 2007, 2007)):
        s, t = max((z for z in spell if y0 <= z[0].year <= y1), key=lambda z: z[1] - z[0])
        diff += [(t - s).days / 365.25 - e[f"{name}からの下落 年数"]]
    mean = sum(a + b for a, b in zip(x, rf)) / span
    diff += [-low / (1 + low) - e[up], mean - e["平均の利益"], np.log(v) / span - mean - e["複利の目減り"]]
    t = tail.set_index("持ち方").loc[g["持ち方"]]
    diff += [n - t[f"{v}%超{'減った' if s < 0 else '増えた'}日"] for (v, s), n in count.items()] + [min(a + b for a, b in zip(x, rf)) - t["最も減った日の損益"]]
    per = (len(days) / ((days[-1] - days[0]).days / 365.25)) ** 0.5
    diff += [money / g["100万円が（万円）"] - 1, low - g["最大の下落幅"], x.mean() / x.std() * per - g["シャープ"], x[~crisis].mean() / x[~crisis].std() * per - g["シャープ 金融危機の7か月を除く"]]
at = days.get_loc(pd.Timestamp("1997-10-27"))  # 損益 ÷ 株のリターン ＝ その日の比率（この日は費用なし）
diff.append(pnl[at] / us.r[days[at]] - new["1997年10月27日の比率"])
n = len(ret)
low, high = (n - 1) // 3 + 1, 2 * (n - 1) // 3 + 1  # 小さい順に並べて3等分する位置（分位点は (期間数−1)/3 番目）
for x, names in ((pred, ("予測 小さい", "予測 中くらい", "予測 大きい")), (miss, (None, None, "予測より荒れた"))):
    line = ret[np.argsort(x, kind="stable")]
    diff += [part.mean() - new[name] for part, name in zip((line[:low], line[low:high], line[high:]), names) if name]
r90 = us.r["1990":].to_list()
block = [r90[k:k + 21] for k in range(0, len(r90) - 20, 21)]
total, size = [sum(b) for b in block], [np.log(sum(x * x for x in b) / 21) / 2 for b in block]
diff += [np.corrcoef(total[:-1], total[1:])[0, 1] - new["リターン相関"], np.corrcoef(size[:-1], size[1:])[0, 1] - new["ボラ相関"]]
ok2 = max(abs(x) for x in diff) < 1e-6
print(f"図3と図7の数字：{'[OK ]' if ok2 else '[NG ]'} 1日ずつの計算との差は最大 {max(abs(x) for x in diff):.0e}（{len(diff)}項目）")
raise SystemExit(0 if ok2 and good else 1)
