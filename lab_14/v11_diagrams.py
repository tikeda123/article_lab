"""v11: 記事の図解。数字は正本CSVから読み、HTMLを Chrome で画像にする。（価格データは不要）

Chrome（または Chromium、Edge）が見つからない場合は、何もせずに終わる。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from common import OUT, read_summary

WIDTH, TALL, MARGIN = 960, 1000, 32  # 縦に長く描いてから、下の余白を切り落とす
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:960px;padding:32px 36px;background:#fff;color:#1a2732;font:16px/1.6 "Noto Sans JP","Noto Sans CJK JP","Hiragino Sans",sans-serif;word-break:auto-phrase}
h1{font-size:26px;line-height:1.4;font-weight:700}
.sub{color:#5b6976;font-size:16px;margin:2px 0 18px}
.row{display:flex;gap:20px;align-items:stretch}
.card{flex:1;border-radius:10px;border-top:5px solid;padding:16px 20px}
.gray{background:#ebeef1;border-color:#7b8a9c}.blue{background:#e2edf7;border-color:#205f9e}.rust{background:#f9eae1;border-color:#b94a22}
h2{font-size:19px;line-height:1.4;font-weight:700}
.lead{font-weight:700;margin:8px 0 6px}
ul{padding-left:20px}li{margin:3px 0;font-size:15px}
.where{color:#5b6976;font-size:14px;margin-top:10px}
.center{display:flex;flex-direction:column}.center>:last-child{margin:auto}
.num{display:inline-flex;width:28px;height:28px;border-radius:50%;color:#fff;align-items:center;justify-content:center;font-size:15px;font-weight:700;margin-right:8px;flex:none}
.gray .num{background:#7b8a9c}.blue .num{background:#205f9e}.rust .num{background:#b94a22}
.head{display:flex;align-items:center}
.arrow{align-self:center;color:#5b6976;font-size:26px;flex:none;width:22px;text-align:center}
.bar{background:#134b5b;color:#fff;border-radius:10px;padding:14px 22px;margin-top:18px;font-size:18px;text-align:center;line-height:1.5}
.note{color:#5b6976;font-size:14px;margin-top:10px}
.tag{display:inline-block;border:1px solid #7b8a9c;color:#5b6976;border-radius:4px;font-size:13px;padding:0 8px;margin-left:10px;font-weight:400;vertical-align:middle}
svg{display:block}svg text{font-family:inherit;fill:#1a2732}
"""
BLUE, RUST, GRAY, INK, MUTED = "#205f9e", "#b94a22", "#7b8a9c", "#1a2732", "#5b6976"

s = read_summary()
win = pd.read_csv(OUT / "v05_win_rate_daily.csv", index_col="method")
edge = pd.read_csv(OUT / "v10_edge_per_trade.csv")
overlap = pd.read_csv(OUT / "v10_overlap.csv")["effective"]
combo = pd.read_csv(OUT / "v09_by_market.csv", index_col="pair")
TOTAL, DOWN, MEDIAN = len(s), int((s["final"] < 100).sum()), s["final"].median()
FEW, MANY = int(overlap.min()), int(overlap.max()) + 1  # 3〜4個分


def flow() -> str:
    """記事の流れ。"""
    cards = [
        ("gray", "結果", "費用を引くと、利益はほとんど残らない",
         [f"{TOTAL}通りのうち{DOWN}通りで資金が減った", f"100万円の中央値は{MEDIAN:.0f}万円", f"3つの指標を組み合わせても、ドル円は{combo.loc['USDJPY', 'final']:.0f}万円"], "「13の手法」〜「惜しかったもの」"),
        ("rust", "なぜ、勝てないのか", "サインに、将来の情報がほとんどない",
         [f"必要な予測力は{edge['needed'].min():.0f}〜{edge['needed'].max():.0f}%、実際はほぼゼロ", f"13の手法は、実質{FEW}〜{MANY}個分", "損切りと利確は、勝ち方の形を変えるだけ"], "「考察」"),
        ("blue", "クオンツの扱い方", "「答え」ではなく「仮説」として確かめる",
         ["測れる言葉に置きかえる", "方向ではなく、値動きの大きさに使う", "信じる前に、疑う"], "「クオンツは」〜「まとめ」"),
    ]
    body = []
    for i, (color, title, lead, points, where) in enumerate(cards, 1):
        if i > 1:
            body.append('<div class="arrow" style="margin:0 -14px">›</div>')
        body.append(f'<div class="card {color}"><div class="head"><span class="num">{i}</span><h2>{title}</h2></div><p class="lead">{lead}</p><ul>{"".join(f"<li>{p}</li>" for p in points)}</ul><p class="where">{where}</p></div>')
    return f'<h1>この記事の流れ</h1><p class="sub">結果を確かめ、理由を考え、使い道を整理します。</p><div class="row">{"".join(body)}</div><div class="bar">情報のないサインは、費用のぶんだけ負ける。使うなら、確かめてから。</div>'


def area() -> str:
    """勝率 × 金額を、面積で見せる。"""
    def panel(method: str, title: str, color: str) -> str:
        r = win.loc[method]
        n, up, down = r["win_rate"], r["avg_win"], r["avg_loss"]
        x0, y0, sx, sy = 12, 142, 3.7, 16.5
        a, h1, h2 = n * sx, up * sy, down * sy
        b = (100 - n) * sx
        gain, loss = round(n * up, -1), round((100 - n) * down, -1)
        svg = f"""<svg width="394" height="288" viewBox="0 0 394 288">
<rect x="{x0}" y="{y0 - h1:.1f}" width="{a:.1f}" height="{h1:.1f}" fill="{BLUE}"/>
<rect x="{x0 + a + 2:.1f}" y="{y0 + 2}" width="{b - 2:.1f}" height="{h2:.1f}" fill="{RUST}"/>
<line x1="{x0}" x2="{x0 + 100 * sx}" y1="{y0 + 1}" y2="{y0 + 1}" stroke="{INK}" stroke-width="1.5"/>
<text x="{x0 + a / 2:.1f}" y="{y0 - h1 / 2 - 4:.1f}" text-anchor="middle" font-size="16" font-weight="700" style="fill:#fff">勝ち {n:.0f}回</text>
<text x="{x0 + a / 2:.1f}" y="{y0 - h1 / 2 + 17:.1f}" text-anchor="middle" font-size="15" style="fill:#fff">平均 +{up:.1f}%</text>
<text x="{x0 + a + b / 2:.1f}" y="{y0 + h2 / 2 - 2:.1f}" text-anchor="middle" font-size="16" font-weight="700" style="fill:#fff">負け {100 - n:.0f}回</text>
<text x="{x0 + a + b / 2:.1f}" y="{y0 + h2 / 2 + 19:.1f}" text-anchor="middle" font-size="15" style="fill:#fff">平均 −{down:.1f}%</text></svg>"""
        return f'<div class="card {color}"><h2>{title}</h2>{svg}<p style="text-align:center;font-size:17px"><b style="color:{BLUE}">利益の合計 約{gain:.0f}%</b>　＜　<b style="color:{RUST}">損失の合計 約{loss:.0f}%</b></p></div>'

    return ('<h1>勝率が高くても低くても、負けた理由は同じ</h1><p class="sub">100回売買したとき。横の長さ＝回数、縦の長さ＝1回の平均損益、面積＝合計。</p><div class="row">'
            + panel("RSI 30/70", "RSI：負けが大きい", "gray") + panel("ゴールデンクロス 50/200", "ゴールデンクロス：負けが多い", "gray")
            + '</div><div class="bar">もうかるかどうかを決めるのは、勝率ではなく面積の差</div><p class="note">日足、4市場の平均。費用・スワップ込み。%は元本に対する割合で、合計は平均値どうしを掛けた概算。</p>')


def rule() -> str:
    """組み合わせの規則。"""
    steps = [("方向", "日足", "200日線より上なら買いだけ<br>下なら売りだけ"), ("きっかけ", "4時間足", "MACDが、その方向に<br>シグナルを抜ける"), ("見送り", "4時間足", "RSIが70以上なら買わない<br>30以下なら売らない")]
    left = "".join(
        f'<div class="card blue" style="border-top:0;border-left:5px solid {BLUE};padding:11px 18px;flex:none"><div class="head"><span class="num">{i}</span><h2>{t}</h2><span class="tag">{tf}</span></div><p style="margin:4px 0 0 36px">{d}</p></div>'
        + '<div style="text-align:center;color:#5b6976;line-height:1.25;font-size:18px">↓</div>'
        for i, (t, tf, d) in enumerate(steps, 1))
    left += '<div style="background:#205f9e;color:#fff;border-radius:10px;padding:10px 18px;text-align:center;font-weight:700">3つそろったら、次の4時間足の始値で売買</div>'
    right = f"""<svg width="420" height="352" viewBox="0 0 420 352">
<rect x="0" y="36" width="300" height="176" fill="#cfe0f1"/><rect x="0" y="212" width="300" height="88" fill="#f3d3c3"/>
<line x1="0" x2="300" y1="36" y2="36" stroke="{BLUE}" stroke-width="2.5"/><line x1="0" x2="300" y1="212" y2="212" stroke="{INK}" stroke-width="1.5" stroke-dasharray="6 4"/><line x1="0" x2="300" y1="300" y2="300" stroke="{RUST}" stroke-width="2.5"/>
<polyline points="0,250 22,232 40,240 60,212 84,186 104,200 128,158 150,172 176,118 198,132 226,82 246,94 272,36" fill="none" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round"/>
<polyline points="60,212 82,226 102,214 126,248 146,236 170,272 188,262 212,300" fill="none" stroke="{RUST}" stroke-width="3" stroke-linejoin="round"/>
<circle cx="60" cy="212" r="7" fill="{INK}" stroke="#fff" stroke-width="2"/><circle cx="272" cy="36" r="7" fill="{BLUE}" stroke="#fff" stroke-width="2"/><circle cx="212" cy="300" r="7" fill="{RUST}" stroke="#fff" stroke-width="2"/>
<text x="310" y="33" font-size="17" font-weight="700">利確</text><text x="310" y="54" font-size="15">ATRの4倍</text>
<text x="310" y="217" font-size="16">買った価格</text>
<text x="310" y="297" font-size="17" font-weight="700">損切り</text><text x="310" y="318" font-size="15">ATRの2倍</text>
<text x="12" y="62" font-size="17" font-weight="700">利益 2</text><text x="12" y="290" font-size="17" font-weight="700">損失 1</text></svg>"""
    return (f'<h1>検証した組み合わせ：3つの条件と、2つの出口</h1><p class="sub">移動平均・MACD・RSIで入り、損切りか利確のどちらかで出ます。</p><div class="row"><div style="flex:1">{left}</div>'
            f'<div class="card gray" style="flex:none;width:462px"><h2>入った後（買いの場合）<span class="tag">イメージ図</span></h2><div style="margin-top:10px">{right}</div></div></div>'
            '<p class="note">ATRは、最近の値動きの平均的な幅（14本）。売りの場合は上下が逆になる。</p>')


def same_source() -> str:
    """どの指標も材料は同じ。"""
    names = ["ゴールデンクロス 50/200", "ゴールデンクロス 25/75", "短期クロス 5/20", "MACD", "RSI", "ストキャスティクス", "ボリンジャー逆張り", "ボリンジャー順張り", "一目均衡表", "ブレイクアウト", "パラボリック", "DMI/ADX", "200本平均＋MACD"]
    chips = "".join(f'<span style="background:#fff;border:1px solid #b8c1cb;border-radius:6px;padding:3px 9px;font-size:14.5px;white-space:nowrap">{n}</span>' for n in names)
    filled = (FEW + MANY) / 2
    boxes = ""
    for i in range(13):
        x, y, part = (i % 5) * 38, (i // 5) * 38, min(max(filled - i, 0), 1)
        boxes += f'<rect x="{x + 1}" y="{y + 1}" width="30" height="30" rx="4" fill="#fff" stroke="#c9a493" stroke-width="1.5"/>'
        if part:
            boxes += f'<rect x="{x + 1}" y="{y + 1}" width="{30 * part}" height="30" rx="4" fill="{RUST}"/>'
    line = '<svg width="150" height="84" viewBox="0 0 150 84"><polyline points="2,62 16,48 28,56 44,30 58,42 74,20 90,38 104,26 118,50 132,34 148,12" fill="none" stroke="#205f9e" stroke-width="3.5" stroke-linejoin="round"/></svg>'
    return ('<h1>名前は13個でも、材料は1つ</h1><p class="sub">どの指標も、過去の価格を別の形に計算し直したものです。</p><div class="row" style="gap:10px">'
            f'<div class="card blue center" style="flex:none;width:196px"><h2>材料は1つ</h2><div>{line}<p class="lead" style="text-align:center">過去の価格</p></div></div><div class="arrow">→</div>'
            f'<div class="card gray"><h2>見た目は13の手法</h2><div style="display:flex;flex-wrap:wrap;gap:7px;margin-top:12px">{chips}</div></div><div class="arrow">→</div>'
            f'<div class="card rust center" style="flex:none;width:232px"><h2>実質は{FEW}〜{MANY}個分</h2><svg width="190" height="114" viewBox="0 0 190 114">{boxes}</svg></div></div>'
            '<div class="bar">指標を増やしても、同じ材料を見直しているだけ</div><p class="note">「実質」は、13手法の毎日の損益の相関から計算した数（4市場×3つの足）。</p>')


def crowded() -> str:
    """知れ渡ると、利益はサインの前に移る。"""
    def panel(title: str, lead: str, color: str, path: str, shade: str, words: str) -> str:
        return f"""<div class="card {color}"><h2>{title}</h2><p style="font-size:15.5px;margin:2px 0 8px">{lead}</p><svg width="394" height="236" viewBox="0 0 394 236">
<rect x="0" y="0" width="394" height="236" rx="6" fill="#fff"/>{shade}
<line x1="190" x2="190" y1="34" y2="212" stroke="{INK}" stroke-width="1.5" stroke-dasharray="5 4"/><text x="190" y="24" text-anchor="middle" font-size="16" font-weight="700">サイン</text>
<polyline points="{path}" fill="none" stroke="{INK}" stroke-width="3.2" stroke-linejoin="round" stroke-linecap="round"/>{words}
<text x="386" y="230" text-anchor="end" font-size="14" style="fill:{MUTED}">時間 →</text></svg></div>"""

    early = panel("知る人が少ないとき", "サインの後に価格が動く", "blue", "10,178 34,172 58,182 84,174 110,181 138,173 164,179 190,174 214,150 236,158 262,118 286,126 314,86 340,92 378,56",
                  '<path d="M190,174 214,150 236,158 262,118 286,126 314,86 340,92 378,56 378,174Z" fill="#cfe0f1"/>', f'<text x="318" y="152" text-anchor="middle" font-size="16" font-weight="700" style="fill:{BLUE}">取れる利益</text>')
    late = panel("誰もが知った後", "先回りの買いで、サインの前に動き終わる", "rust", "10,178 34,170 56,150 78,158 102,118 124,126 148,84 168,90 190,62 214,56 238,66 264,58 290,67 318,59 346,66 378,60",
                 '<path d="M34,170 56,150 78,158 102,118 124,126 148,84 168,90 190,62 190,174 34,174Z" fill="#f3d3c3"/>', f'<text x="138" y="152" text-anchor="middle" font-size="16" font-weight="700" style="fill:{RUST}">先回り</text><text x="290" y="98" text-anchor="middle" font-size="16" font-weight="700">利益は残っていない</text>')
    return f'<h1>知れ渡ると、利益はサインの前に移る<span class="tag">イメージ図</span></h1><p class="sub">同じ「ゴールデンクロスが出たら買う」でも、知っている人の数で結果が変わります。</p><div class="row">{early}{late}</div><div class="bar">先に買う人が増えるほど、サインを待つ人の取り分は減る</div><p class="note">仕組みを説明するための図で、実際の価格データではない。</p>'


def zero_sum() -> str:
    """株式と為替の違い。"""
    def box(x, y, w, h, text, fill, color="#fff", size=16):
        lines = text.split("|")
        t = "".join(f'<text x="{x + w / 2}" y="{y + h / 2 + 6 + (i - (len(lines) - 1) / 2) * 21}" text-anchor="middle" font-size="{size}" font-weight="700" style="fill:{color}">{v}</text>' for i, v in enumerate(lines))
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}"/>{t}'

    def arrow(x1, y1, x2, y2, color):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="3" marker-end="url(#{"b" if color == BLUE else "r" if color == RUST else "g"})"/>'

    defs = "<defs>" + "".join(f'<marker id="{k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0,0 10,5 0,10Z" fill="{c}"/></marker>' for k, c in (("b", BLUE), ("r", RUST), ("g", GRAY))) + "</defs>"
    stock = f'<svg width="394" height="226" viewBox="0 0 394 226">{defs}{box(107, 6, 180, 56, "企業が生む利益", BLUE)}{arrow(160, 64, 100, 122, BLUE)}{arrow(234, 64, 294, 122, BLUE)}{box(22, 126, 150, 60, "投資家 A|＋", "#fff", INK)}{box(222, 126, 150, 60, "投資家 B|＋", "#fff", INK)}<text x="197" y="214" text-anchor="middle" font-size="15.5">外から利益が入るので、両方が増えることもある</text></svg>'
    forex = f'<svg width="394" height="226" viewBox="0 0 394 226">{box(0, 24, 140, 60, "参加者 A|＋", "#fff", INK)}{box(254, 24, 140, 60, "参加者 B|−", "#fff", INK)}{arrow(250, 54, 146, 54, RUST)}<text x="198" y="42" text-anchor="middle" font-size="15.5">Bの損失</text><text x="198" y="78" text-anchor="middle" font-size="15.5">＝Aの利益</text>{arrow(70, 86, 156, 132, GRAY)}{arrow(324, 86, 238, 132, GRAY)}{box(122, 134, 150, 48, "業者（費用）", MUTED)}<text x="197" y="214" text-anchor="middle" font-size="15.5">全員の損益を足すと、ゼロから費用を引いた額になる</text></svg>'
    return f'<h1>利益は、どこから来るのか</h1><p class="sub">株式と為替では、売買する人たちの外から入ってくるお金が違います。</p><div class="row"><div class="card blue"><h2>株式：企業の利益という源がある</h2><div style="margin-top:12px">{stock}</div></div><div class="card rust"><h2>為替：誰かの利益は、誰かの損失</h2><div style="margin-top:12px">{forex}</div></div></div><div class="bar">為替で勝つには「なぜ、相手は損を引き受けるのか」の答えが必要</div><p class="note">わかりやすくするために単純にした図。株式でも、売買のタイミングで競う部分は為替と同じになる。</p>'


def process() -> str:
    """サインとして使う場合と、仮説として扱う場合。"""
    def step(title, text, color, number=None):
        mark = f'<span class="num" style="background:{color};width:25px;height:25px;font-size:14px;margin-right:6px">{number}</span>' if number else ""
        return f'<div style="flex:1;background:#fff;border-radius:8px;padding:11px 12px;border:1px solid #c5ced8"><div class="head" style="font-weight:700;line-height:1.35">{mark}<span>{title}</span></div><p style="font-size:14.5px;line-height:1.5;margin-top:5px">{text}</p></div>'

    to = '<div class="arrow" style="width:14px;font-size:22px">›</div>'
    usual = to.join([step("サインを覚える", "形や設定を知る", GRAY), step("サインどおりに売買する", "勝率や、うまくいった例で判断する", GRAY), step("負けが続いたら、別のサインへ", "最初に戻る ↩", GRAY)])
    quant = to.join([step("仮説", "なぜ利益が出る？<br>誰が損を負う？", BLUE, 1), step("数字", "サインの強さを<br>測れる形にする", BLUE, 2), step("検証", "費用を引く。<br>試した数も数える", BLUE, 3), step("確認", "別の市場と、<br>別の期間で試す", BLUE, 4), step("運用", "小さく使い、<br>成績を見張る", BLUE, 5)])
    drop = f'<div style="display:flex;margin-top:8px"><div style="flex:2"></div><div style="flex:2.1;text-align:center;color:{RUST};font-weight:700;font-size:16px;border:2px dashed {RUST};border-radius:8px;padding:5px;background:#fff">③か④で不合格なら、捨てる</div><div style="flex:.95"></div></div>'
    return f'<h1>違いは、指標ではなく確かめ方にある</h1><p class="sub">同じゴールデンクロスでも、売買までの道のりが違います。</p><div class="card gray"><h2>よくある使い方：サインを「答え」として使う</h2><div class="row" style="gap:6px;margin-top:10px">{usual}</div></div><div class="card blue" style="margin-top:16px"><h2>クオンツの扱い方：サインを「仮説」として扱う</h2><div class="row" style="gap:6px;margin-top:10px">{quant}</div>{drop}</div><div class="bar">売買は最初の一歩ではなく、最後の一歩</div>'


DIAGRAMS = {"v11_flow": flow, "v11_win_rate_area": area, "v11_rule": rule, "v11_same_source": same_source, "v11_crowded": crowded, "v11_zero_sum": zero_sum, "v11_process": process}


def find_browser() -> str | None:
    names = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")
    apps = ("Google Chrome.app/Contents/MacOS/Google Chrome", "Chromium.app/Contents/MacOS/Chromium", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
    places = [os.environ.get("CHROME_PATH"), *(shutil.which(n) for n in names), *(f"/Applications/{a}" for a in apps)]
    return next((p for p in places if p and Path(p).exists()), None)


def trim(png: Path) -> None:
    """下の白い余白を切り落とす。"""
    image = Image.open(png).convert("RGB")
    used = np.flatnonzero((np.asarray(image) < 250).any(axis=(1, 2)))
    bottom = int(used[-1]) + 1 + MARGIN * 2
    if bottom > image.height:
        sys.exit(f"{png.name} が枠に収まっていません。TALL を大きくしてください。")
    image.crop((0, 0, image.width, bottom)).save(png, optimize=True)


def main() -> None:
    browser = find_browser()
    if not browser:
        print("Chrome が見つからないため、図解は作り直しません（場所は CHROME_PATH で指定できます）。")
        return
    with tempfile.TemporaryDirectory() as tmp:
        for name, draw in DIAGRAMS.items():
            page = Path(tmp) / f"{name}.html"
            page.write_text(f'<!doctype html><html lang="ja"><meta charset="utf-8"><style>{CSS}</style><body>{draw()}</body></html>', encoding="utf-8")
            png = OUT / f"{name}.png"
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", f"--user-data-dir={tmp}/profile", "--force-device-scale-factor=2",
                            f"--window-size={WIDTH},{TALL}", f"--screenshot={png}", page.as_uri()], check=True, capture_output=True, timeout=90)
            trim(png)
            print(f"  -> results/{name}.png")


if __name__ == "__main__":
    sys.exit(main())
