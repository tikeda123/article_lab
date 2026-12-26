"""v10: 骨子とREADMEに書いた数字を、results/ の正本CSVと照合する。（CSVだけで動く）

正本CSVから本文と同じ書き方の文字列を作り、それが文書に含まれるかを調べる。
"""
from __future__ import annotations

import sys

import pandas as pd

from common import HERE, OUT

read = lambda f: pd.read_csv(OUT / f"{f}.csv")
v2, v3, v4, v6, v7 = map(read, ("v02_markets", "v03_persistence", "v04_decompose", "v06_var", "v07_markets"))
v5 = read("v05_sizing").set_index("設定")
var = v6[v6["倍率"] == "過去の1%分位"].reset_index(drop=True)
us, main = v4.iloc[0], v5.iloc[0]
OUTLINE, JA, EN = (("骨子", "article/article_outline.ja.md"), ("README.ja", "README.ja.md"), ("README", "README.md"))
TEXT = {name: (HERE / path).read_text(encoding="utf-8") for name, path in (OUTLINE, JA, EN)}


def num(v: float, d: int = 2) -> str:
    return f"{v:+.{d}f}".replace("-", "−")


def pct(v: float, d: int = 1, sign: str = "+") -> str:
    return f"{100 * v:{sign}.{d}f}%".replace("-", "−")


def span(r, d: int, sep: str = "〜", unit: str = "%") -> str:
    lo, hi = pct(r["区間下"], d), pct(r["区間上"], d)
    return f"{lo if unit else lo[:-1]}{sep}{hi}"


items = []  # (文書, 項目, 文書にあるはずの表記)
add = lambda doc, label, text: items.append((doc, label, text))

# 骨子
O = "骨子"
add(O, "値動きの大きさの相関", f"値動きの大きさが {num(v3['ボラ相関'][0])}")
add(O, "リターンの相関", f"リターンが {num(v3['リターン相関'][0])}")
for _, r in v7.iterrows():
    add(O, f"値動きの大きさの相関 {r['市場']}", f"| {r['市場']} | {num(r['ボラ相関'])} |")
lo, mid, hi = us["予測 低中高の平均リターン"].replace("-", "−").split(" / ")
add(O, "予測3群の平均", f"低い {lo}、中くらい {mid}、高い {hi}")
lo, mid, hi = us["外れ 低中高の平均リターン"].replace("-", "−").split(" / ")
add(O, "外れ3群の平均", f"予測より静かだった期間は {lo}、ほぼ予測どおりは {mid}、予測より荒れた期間は {hi}")
add(O, "予測できた分の相関", f"予測できた分は {num(us['予測相関'])}（偶然の範囲 ±{us['予測 偶然の範囲'].split('+')[-1]} の中）")
add(O, "外れた分の相関", f"外れた分は {num(us['外れ相関'])}（±{us['外れ 偶然の範囲'].split('+')[-1]} の外）")
add(O, "固定保有との差", f"差は年 {pct(main['差（年率）'])}。ただし95%区間は {span(main, 1, unit='')}")
r = v5.loc["S&P 500（1969〜2023年）"]
add(O, "固定保有との差 S&P 500", f"{pct(r['差（年率）'])}（{span(r, 1, unit='')}）")
for name, key in {"主な設定": "主：回帰予測、毎日判断", "21日ごとに判断": "21日ごとに判断", "直近10日の実績": "直近10日の実績", "直近126日の実績": "直近126日の実績", "費用0.20%": "費用0.20%"}.items():
    r = v5.loc[key]
    add(O, f"固定保有との差 {name}", f"| {name} | {pct(r['差（年率）'])} | {span(r, 1, unit='')} |")
r = v5.loc["直近21日の実績"]
add(O, "固定保有との差 直近21日", f"直近21日の実績では {pct(r['差（年率）'])}、{span(r, 1, unit='')}")
add(O, "人工市場での差", f"無関係なら {pct(v2['差の平均'][0])} の差")
add(O, "検出できる差", f"年{pct(main['検出できる差'], 1, '')}ほどの差から")
add(O, "1年ボラティリティの範囲", f"固定保有が {main['1年ボラ 固定'].replace('%', '', 1)}、保有量を変えると {main['1年ボラ 調整'].replace('%', '', 1)}")
add(O, "最悪1%の日", f"{pct(-main['最悪1% 固定'], 1, '')} から {pct(-main['最悪1% 調整'], 1, '')} へ")
add(O, "最大の下落幅", f"{pct(main['最大下落 固定'], 0, '')} から {pct(main['最大下落 調整'], 0, '')}")
add(O, "VaRの超過 21日間の最大", f"最大{var['21日間の最大'][0]}回から{var['21日間の最大'][1]}回へ")
add(O, "VaRの超過 S&P 500", f"超過が {pct(var['超過の割合'][3], 1, '')} あり")

# 日英のREADME
for doc, sep in (("README.ja", "〜"), ("README", " to ")):
    add(doc, "リターンとボラティリティの相関", f"{num(v3['リターン相関'][0])}{'、ボラティリティ' if doc == 'README.ja' else ', volatility'} {num(v3['ボラ相関'][0])}")
    add(doc, "外れた分の相関", num(us["外れ相関"]) + ("（偶然の範囲 " if doc == "README.ja" else " (range of chance ") + us["外れ 偶然の範囲"].replace("-", "−").replace("〜", sep))
    add(doc, "固定保有との差", pct(main["差（年率）"], 2))
    for key, r in v5.iterrows():
        if "S&P" not in key:
            add(doc, f"設定ごとの差 {key}", f" {pct(r['差（年率）'], 2)} | {span(r, 2, sep)} |")
    for _, r in v7.iterrows():
        add(doc, f"市場ごとの相関 {r['市場']}", f"| {num(r['ボラ相関'])} | {num(r['外れ相関'])} | {num(r['外れ下'])}{sep}{num(r['外れ上'])} |")
    for _, r in v7.iloc[1:].iterrows():
        if r["平均比率"] < 0.9999:
            add(doc, f"市場ごとの差 {r['市場']}", f"| {pct(r['差（年率）'], 2)} | {span(r, 2, sep)} |")
    for _, r in var.iterrows():
        add(doc, f"VaR {r['市場']} {r['方式'][:4]}", f"| {pct(r['超過の割合'], 2, '')} | {r['21日間の最大']}{'回' if doc == 'README.ja' else ''} | {pct(r['超過の翌日も超過'], 1, '')} |")
    add(doc, "リスク量の縮小", (f"{main['最大÷最小 固定']:.1f} から {main['最大÷最小 調整']:.1f} へ、{main['比の縮小']:.0%}縮小" if doc == "README.ja"
                          else f"from {main['最大÷最小 固定']:.1f} to {main['最大÷最小 調整']:.1f}, a {main['比の縮小']:.0%} cut"))
    add(doc, "最悪1%の日", f"| {pct(main['最悪1% 調整'], 2, '')} | {pct(main['最悪1% 固定'], 2, '')} |")
    add(doc, "最大の下落幅", f"| {pct(main['最大下落 調整'], 0, '')} | {pct(main['最大下落 固定'], 0, '')} |")

rows = [{"文書": doc, "項目": label, "表記": text, "一致": text in TEXT[doc]} for doc, label, text in items]
for r in rows:
    print(f"  [{'OK ' if r['一致'] else 'NG '}] {r['文書']} {r['項目']}： {r['表記'].strip(' |')}")
t = pd.DataFrame(rows)
t.to_csv(OUT / "v10_article_numbers.csv", index=False)
print(f"\n{int(t['一致'].sum())}/{len(t)} 項目が一致")
sys.exit(0 if t["一致"].all() else 1)
