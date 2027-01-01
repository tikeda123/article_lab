"""put_price_tool.html の値段を、別に書いた計算と照合する。

使い方（リポジトリのルートから。Python標準ライブラリとNode.jsだけを使う）:
    python3 lab_16/check_prices.py
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist

HTML = Path(__file__).with_name("put_price_tool.html")
N = NormalDist().cdf
SPOT, RATE, DIVIDEND = 7345, 0.043, 0.011

# README と記事に載せた例: (守る株の額, 何%下, 日数, VIX, 何日後) -> (保険料ドル, 保険料%, 満期の最大損失%, その日に株が20%下の時の損益%)
EXAMPLES = {
    (10000, 20, 180, 22, 60): (84, 0.84, 20.8, -13.6),
    (10000, 20, 180, 35, 60): (188, 1.88, 21.9, -13.0),
    (10000, 10, 180, 22, 60): (215, 2.15, 12.2, -9.4),
    (10000, 20, 365, 22, 60): (178, 1.78, 21.8, -12.9),
    (73447, 15, 365, 22, 90): (1863, 2.54, 17.5, -11.4),
}


def volatility(spot, strike, days, vix):
    """VIXから、その期間と行使価格の変動率を推定する。"""
    vix3m = 0.048324 + 0.842999 * vix
    t, t30, t93 = max(days, 1) / 365, 30 / 365, 93 / 365
    if t <= t93:
        weight = (max(t, t30) - t30) / (t93 - t30)
        total = (1 - weight) * vix**2 * t30 + weight * vix3m**2 * t93
        base = math.sqrt(total / max(t, t30))
    else:
        pull = lambda u: -math.expm1(-3 * u) / (3 * u)
        base = math.sqrt(0.23**2 + (vix3m**2 - 0.23**2) * pull(t) / pull(t93))
    skew = 0.9 - 0.195 * math.log(strike / spot) / (base * math.sqrt(max(t, 7 / 365)))
    return base * min(max(skew, 0.5), 2.5)


def price(kind, spot, strike, days, vix):
    """ブラック・ショールズ式。先渡し価格を使う書き方で計算する。"""
    if days <= 0:
        return max(strike - spot if kind == "put" else spot - strike, 0)
    t = max(days, 1) / 365
    spread = volatility(spot, strike, days, vix) * math.sqrt(t)
    forward = spot * math.exp((RATE - DIVIDEND) * t)
    d2 = math.log(forward / strike) / spread - spread / 2
    call = math.exp(-RATE * t) * (forward * N(d2 + spread) - strike * N(d2))
    return call if kind == "call" else call - math.exp(-RATE * t) * (forward - strike)


def run_tool(code):
    """HTMLから値段のモデルだけを取り出し、Node.jsで動かす。"""
    model = re.search(r'<script id="model">(.*?)</script>', HTML.read_text(encoding="utf-8"), re.S).group(1)
    done = subprocess.run(["node", "-"], input=model + code, capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def main():
    grid = [(kind, SPOT * move, SPOT * (1 + gap / 100), days, vix / 100)
            for kind, gaps in (("put", range(-40, 0, 3)), ("call", (5, 10, 15))) for gap in gaps
            for days in (1, 14, 30, 60, 93, 94, 180, 365) for vix in (9, 22, 35, 80) for move in (0.6, 0.8, 1, 1.1)]
    tool = run_tool(f"console.log(JSON.stringify({json.dumps(grid)}.map(g => optionPrice(...g, {RATE}, {DIVIDEND}))))")
    worst = max(abs(a - price(*g)) for a, g in zip(tool, grid))
    print(f"値段 {len(grid):,}通り: 差の最大 {worst:.1e} ポイント")
    ok = worst < 1e-6

    for (amount, down, days, vix, later), expected in EXAMPLES.items():
        strike, v = SPOT * (1 - down / 100), vix / 100
        cost = price("put", SPOT, strike, days, v) / SPOT
        after = price("put", 0.8 * SPOT, strike, days - later, min(v + 0.3, 0.9)) / SPOT
        mine = (round(cost * amount), round(100 * cost, 2), round(down + 100 * cost, 1), round(100 * (-0.2 + after - cost), 1))
        c = dict(spot=SPOT, strike=down / 100, days=days, vix=v, rate=RATE, dividend=DIVIDEND, vixBeta=1.5, sellPut=0, sellCall=0)
        screen = run_tool(f"const h = hedge({json.dumps(c)}); console.log(JSON.stringify([h.premium / {SPOT} * {amount}, 100 * h.premium / {SPOT}, -h.profit(-.5, {days}), h.profit(-.2, {later})]))")
        same = mine == expected and all(abs(a - b) <= t for a, b, t in zip(screen, expected, (0.5, 0.005, 0.05, 0.05)))
        ok &= same
        print("[OK]" if same else "[NG]", f"{amount:,}ドル {down}%下 {days}日 VIX{vix}: 保険料 {mine[0]:,}ドル（{mine[1]}%） 最大損失 {mine[2]}% {later}日後に株が20%下なら {mine[3]}%")
    print("一致しました" if ok else "一致しません")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
