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
v3, v4 = read("v03_persistence").iloc[0], read("v04_decompose").iloc[0]
v5 = read("v05_sizing").set_index("設定")
v11, siz = read("v11_forecast_methods", index_col=0), read("v11_sizing_by_method").set_index("方法")
v12, ex, v13, v14 = read("v12_stop_width"), read("v12_stop_width_extra"), read("v13_equal_risk"), read("v14_options").iloc[0]
yen = read("v16_yen").iloc[0]
main = v5.loc["主：回帰予測、毎日判断"]


def pct(v: float, d: int = 0, sign: str = "") -> str:
    return f"{100 * v:{sign}.{d}f}%".replace("-", "−")


def num(v: float, d: int = 2, sign: str = "") -> str:
    return f"{v:{sign}.{d}f}".replace("-", "−")


items = []
add = lambda label, text, doc=A: items.append((doc, label, text))

# 予測できること、できないこと
add("続くか", f"の相関は{num(v3['リターン相関'])}、値動きの大きさの相関は{num(v3['ボラ相関'], 2, '+')}でした")
for name, x in zip(("小さい", "中くらい", "大きい"), v4["予測 低中高の平均リターン"].replace("-", "−").split(" / ")):
    add(f"予測の群 {name}", f"| {name} | {x} |")
add("図2の最小と最大", f"静かな時期は約{yen['最小']:.2f}万円、最も荒れた時期は約{yen['最大']:.1f}万円")
assert yen["最大"] / yen["最小"] > 30
assert v14["R2 両方"] - v14["R2 VIX"] < 0.01  # 過去の値動きからわかることは、VIXにほぼ入っている
# 1 持つ量
add("年率15%の1日分", f"1日ではおよそ{15 / 252**0.5:.1f}%")
for f, t in ((10, "100万円（上限）"), (20, "75万円"), (30, "50万円"), (60, "25万円")):
    assert round(100 * min(1, 15 / f)) == int(t.split("万")[0])
    add(f"早見表 {f}%", f"| {f}% | {t} |")
rng = lambda s: s.replace("%", "", 1)
add("対象の年数", f"米国株の約{int(main['年数'])}年分")
add("1年の値動きの大きさ", f"固定して持つと{rng(main['1年ボラ 固定'])}、予測に合わせると{rng(main['1年ボラ 調整'])}でした")
add("最大÷最小", f"{main['最大÷最小 固定']:.1f}倍から{main['最大÷最小 調整']:.1f}倍に縮まって")
span = f"{pct(main['区間下'], 1, '+')[:-1]}〜{pct(main['区間上'], 1, '+')}"
add("利益の差", f"利益の差は年{pct(main['差（年率）'], 1, '+')}で")
add("利益の差の区間", f"は{span}でした")
add("コードの方法 最大÷最小", f"最も静かな1年の{siz.loc['直近ほど重くする平均（0.94）', '最大÷最小 調整']:.1f}倍でした")
# 2 配分
g = v13[v13["設定"] == "主：3市場、直近63日"]
SAME, RISK = (g[g["持ち方"] == k].set_index("市場") for k in ("同じ金額", "予測に合わせる"))
Q, U, T = "NASDAQ100（QQQ）", "ドル円", "ビットコイン"
add("同じ金額のリスク", f"値動きの{pct(SAME.loc[T, 'リスクの割合'])}はビットコインから")
add("平均の配分", f"QQQが{pct(RISK.loc[Q, '平均比率'])}、ドル円が{pct(RISK.loc[U, '平均比率'])}、ビットコインが{pct(RISK.loc[T, '平均比率'])}")
add("配分後のリスク", "リスクの割合は" + "、".join(pct(RISK.loc[k, "リスクの割合"]) for k in (Q, U, T)) + "に近づきました")
add("配分のリターン", f"年{pct(SAME['全体の年率平均'].iloc[0], 1, '+')}から{pct(RISK['全体の年率平均'].iloc[0], 1, '+')}に下がって")
assert all(round(x["全体の年率平均"].iloc[0] / x["全体の年率ボラ"].iloc[0], 1) == 1.3 for x in (SAME, RISK))
add("判定の表 配分", f"当たった（{pct(SAME['リスクの割合'].max())}から{pct(RISK['リスクの割合'].max())}）")
# 3 損切り
for d in (0.4, 0.8):
    width = d * 5**0.5
    add(f"数量の例 {d}%", f"| {d}% | {width:.2f}% | 約{100 / width:.0f}万円 |")
e = ex.iloc[0]
add("損切り 同じ幅", f"静かな時期が{pct(e['固定 当たり 静か'])}、荒れた時期が{pct(e['固定 当たり 荒れ'])}でした")
add("損切り 直近21日", f"静かな時期が{pct(e['予測 当たり 静か'])}、荒れた時期が{pct(e['予測 当たり 荒れ'])}です")
p = v12[v12["設定"] == "主な設定"].set_index("市場")
q = p["予測 差の大きさの比"]
assert q.iloc[0] <= 0.5 < q.iloc[1:].min()
add("判定の表 損切り", f"ドル円は当たり（{q.iloc[0]:.2f}倍）、ほかの3市場は外れた（{q.iloc[1:].min():.2f}〜{q.iloc[1:].max():.2f}倍）")
h = 100 * ex["回帰 差"].abs()
add("回帰の偏り", f"ドル円で{h.iloc[0]:.0f}ポイント、ほかの3市場で{np.ceil(h.iloc[1:].max()):.0f}ポイント以内")
n = -100 * ex["0.94 差"]
assert (n > 0).all()
add("コードの方法 損切りの偏り", f"逆向きの偏りが{n.min():.0f}〜{n.max():.0f}ポイント残ります")
assert max(ex[f"{k} 損益"].abs().max() for k in ("固定", "予測", "0.94", "回帰")) < 0.0003  # 平均損益はほぼゼロ
assert str(e["開始"])[:4] == "2013"
# 限界と条件
add("予測より荒れた期間", f"平均リターンは{v4['外れ 低中高の平均リターン'].replace('-', '−').split(' / ')[2]}でした")
add("最大の下落幅", f"{pct(main['最大下落 固定'])}から{pct(main['最大下落 調整'])}に")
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
exec(codes[0], env)
day, hold, ret = env["day"], env["hold"], env["ret"]
one = pd.Series(np.nan, ret.index)  # 1日ずつの素朴な計算
v = None
for t, x in ret.dropna().items():
    v = x * x if v is None else 0.94 * v + 0.06 * x * x
    one[t] = v**0.5
gap1 = (day - one).abs().max()
i = 1000
gap2 = abs(env["pnl"].iloc[i] - 1e6 * min(1, 0.15 / (one.iloc[i - 2] * 252**0.5)) * ret.iloc[i])
gap4 = (env["size"] * env["width"] - 1e4).abs().max()  # 損切りになったときの損失は1万円
env2 = {"year": level.pct_change().pow(2).ewm(alpha=0.06, adjust=False).mean().pow(0.5).iloc[63:] * 252**0.5}
exec(codes[1], env2)
gap3 = (env2["w"].sum(axis=1) - 1).abs().max()
ok = gap1 < 1e-12 and gap2 < 1e-6 and gap3 < 1e-12 and gap4 < 1e-6
print(f"記事のコード：{'[OK ]' if ok else '[NG ]'} 1日ずつの計算との差 {gap1:.0e}、損益の差 {gap2:.0e}円、配分の合計のずれ {gap3:.0e}、損切りの損失のずれ {gap4:.0e}円")
print(f"  参考：QQQでの保有額の範囲 {hold.iloc[63:].min() / 1e4:.0f}〜{hold.max() / 1e4:.0f}万円")
raise SystemExit(0 if ok and good else 1)
