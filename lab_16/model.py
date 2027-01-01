"""lab_16 共通: 記事の条件、プットの値段のモデル、1回分の計算、データの読み込み。"""
from __future__ import annotations

import csv
import datetime
import math
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
MARKET = HERE / "data/market.csv"

# 記事の例: 2026年11月30日の終値で、15%下・1年のプットを買う
SPOT, VIX, VIX3M, RATE, DIVIDEND = 7344.73, 0.2185, 0.2263, 0.04314, 0.01069
DOWN, DAYS = 0.15, 365
POINT = 10  # XSP 1枚は、S&P 500の1ポイントが10ドル

# ---- 値段のモデル ----
LONG_VOL, LONG_SPEED = 0.23, 3.0   # 長期の変動率の水準と、そこへ近づく速さ
SKEW_A, SKEW_B = 0.9, -0.195       # 行使価格が株価から離れるほど割高になる度合い
V3_C0, V3_C1 = 0.048324, 0.842999  # VIXから、約3か月分のVIX3Mを推定する式

# ---- 買う時の費用 ----
FEE, TICK = 0.02, 2e-5  # 保険料の2% ＋ 株価の0.002%


def normal(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2))


def vix3m_of(vix: float) -> float:
    return V3_C0 + V3_C1 * vix


def base_vol(days: float, vix: float, vix3m: float) -> float:
    """期間に合わせた変動率。30〜93日は2つの間をつなぎ、その先は長期の水準へ近づける。"""
    t, t30, t93 = max(days, 1) / 365, 30 / 365, 93 / 365
    if t > t93:
        pull = lambda u: (1 - math.exp(-LONG_SPEED * u)) / (LONG_SPEED * u)
        return math.sqrt(LONG_VOL**2 + (vix3m**2 - LONG_VOL**2) * pull(t) / pull(t93))
    x, w30, w93 = max(t, t30), vix**2 * t30, vix3m**2 * t93
    return math.sqrt((w30 + (w93 - w30) * (x - t30) / (t93 - t30)) / x)


def implied_vol(spot: float, strike: float, days: float, vix: float, vix3m: float) -> float:
    base = base_vol(days, vix, vix3m)
    skew = SKEW_A + SKEW_B * math.log(strike / spot) / (base * math.sqrt(max(days / 365, 7 / 365)))
    return base * min(2.5, max(0.5, skew))


def put_price(spot: float, strike: float, days: float, vix: float, vix3m: float, rate: float, dividend: float, vol_up: float = 0) -> float:
    """ブラック・ショールズ式によるプットの値段。vol_up: 変動率をこの分だけ高くする（0.02 = 2点）"""
    if days <= 0:
        return max(strike - spot, 0.0)
    t = max(days, 1) / 365
    s = max(implied_vol(spot, strike, days, vix, vix3m) + vol_up, 0.04) * math.sqrt(t)
    d1 = (math.log(spot / strike) + (rate - dividend) * t) / s + s / 2
    d2 = d1 - s
    return strike * math.exp(-rate * t) * normal(-d2) - spot * math.exp(-dividend * t) * normal(-d1)


def premium(down: float = DOWN, days: float = DAYS, move: float = 0, vix: float = VIX, vix3m: float | None = VIX3M) -> float:
    """記事の例の保険料（最初の株価に対する割合）。move: 株価がそこまで動いた後の値段。vix3m=None なら推定する"""
    v3 = vix3m_of(vix) if vix3m is None else vix3m
    return put_price(SPOT * (1 + move), SPOT * (1 - down), days, vix, v3, RATE, DIVIDEND) / SPOT


# ---- 過去のデータ ----
@dataclass
class Market:
    date: list[str]
    day: list[int]  # 日数の計算用の通し番号
    close: list[float]
    vix: list[float]
    vix3m: list[float]
    rate: list[float]
    dividend: list[float]
    growth: list[float]  # 配当込みの株の価値（最初の日が1）


def load_market() -> Market:
    if not MARKET.exists():
        raise SystemExit("data/market.csv がありません。先に python3 lab_16/get_data.py を実行してください。")
    with open(MARKET, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    col = lambda k, unit=1.0: [float(r[k]) / unit for r in rows]
    date = [r["date"] for r in rows]
    day = [datetime.date.fromisoformat(d).toordinal() for d in date]
    close, dividend, growth = col("close"), col("dividend"), [1.0]
    for i in range(1, len(rows)):
        growth.append(growth[-1] * close[i] / close[i - 1] * (1 + dividend[i - 1] * (day[i] - day[i - 1]) / 365))
    return Market(date, day, close, col("vix", 100), col("vix3m", 100), col("rate"), dividend, growth)


def month_ends(m: Market) -> list[int]:
    """月末の営業日。データの最後の日は、月末と決まらないので含めない"""
    return [i for i in range(len(m.date) - 1) if m.date[i][:7] != m.date[i + 1][:7]]


# ---- 1回分の計算 ----
@dataclass
class Contract:
    """start日の終値で株とプットを買い、end日の満期まで持つ。元手は、株とプットの代金の合計"""
    market: Market
    start: int
    end: int
    down: float = DOWN
    fee: float = FEE
    vol_up: float = 0

    def __post_init__(self) -> None:
        self.spot = self.market.close[self.start]
        self.strike = self.spot * (1 - self.down)
        self.cost = self.put(self.start) * (1 + self.fee) + TICK * self.spot  # 費用込みの保険料

    def put(self, i: int) -> float:
        """i日の終値での、プットの値段"""
        m = self.market
        return put_price(m.close[i], self.strike, m.day[self.end] - m.day[i], m.vix[i], m.vix3m[i], m.rate[i], m.dividend[i], self.vol_up)

    def stock_return(self, i: int) -> float:
        """i日までの、株だけの損益（%、配当込み）"""
        return 100 * (self.market.growth[i] / self.market.growth[self.start] - 1)

    def insured_return(self, i: int) -> float:
        """i日までの、株＋プットの損益（%、配当込み）"""
        stock = self.spot * self.market.growth[i] / self.market.growth[self.start]
        return 100 * ((stock + self.put(i)) / (self.spot + self.cost) - 1)

    @property
    def premium_pct(self) -> float:
        return 100 * self.cost / self.spot

    @property
    def paid(self) -> bool:
        """満期に保険金が出たか"""
        return self.market.close[self.end] < self.strike


def buy_every_month(m: Market, months: int = 12, **conditions) -> list[Contract]:
    """毎月末に1回ずつ買い、months か月後の月末を満期とする"""
    e = month_ends(m)
    return [Contract(m, a, b, **conditions) for a, b in zip(e, e[months:])]


def summarize(contracts: list[Contract]) -> dict:
    stock, insured = [c.stock_return(c.end) for c in contracts], [c.insured_return(c.end) for c in contracts]
    n, paid = len(contracts), sum(c.paid for c in contracts)
    better = sum(b > a for a, b in zip(stock, insured))
    return {
        "回数": n, "平均の保険料%": sum(c.premium_pct for c in contracts) / n,
        "最悪の損益% 株だけ": min(stock), "最悪の損益% 株＋プット": min(insured),
        "平均の損益% 株だけ": sum(stock) / n, "平均の損益% 株＋プット": sum(insured) / n,
        "20%を超えて減った回数 株だけ": sum(x < -20 for x in stock), "20%を超えて減った回数 株＋プット": sum(x < -20 for x in insured),
        "保険金が出た回数": paid, "保険金が出た割合%": 100 * paid / n, "株だけより良かった回数": better, "株だけより良かった割合%": 100 * better / n,
    }


def write_csv(path: Path, head: list[str], rows: list[list]) -> None:
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)
    print(f"  -> {path.parent.name}/{path.name}")
