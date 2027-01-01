"""値段のモデルだけで計算する表（記事の3・4節と、実験1〜3）。市場データは使わない。"""
from __future__ import annotations

import math

from model import DAYS, DIVIDEND, DOWN, OUT, POINT, RATE, SPOT, VIX, VIX3M, base_vol, implied_vol, normal, premium, put_price, write_csv

contract = SPOT * POINT  # XSP 1枚が表す株の額
p = premium()

print("計算の手順（15%下・1年、2026年11月30日）")
strike = SPOT * (1 - DOWN)
vol = implied_vol(SPOT, strike, DAYS, VIX, VIX3M)
d1 = (math.log(SPOT / strike) + RATE - DIVIDEND) / vol + vol / 2
d2 = d1 - vol
strike_side, stock_side = strike * math.exp(-RATE) * normal(-d2), SPOT * math.exp(-DIVIDEND) * normal(-d1)
assert abs(strike_side - stock_side - put_price(SPOT, strike, DAYS, VIX, VIX3M, RATE, DIVIDEND)) < 1e-9
steps = [
    ["行使価格 K", f"{strike:.2f}"], ["1年分の変動率%（行使価格に合わせる前）", f"{100 * base_vol(DAYS, VIX, VIX3M):.2f}"], ["行使価格に合わせる倍率", f"{vol / base_vol(DAYS, VIX, VIX3M):.3f}"],
    ["使う変動率%", f"{100 * vol:.2f}"], ["d1", f"{d1:.4f}"], ["d2", f"{d2:.4f}"], ["N(-d2)", f"{normal(-d2):.5f}"], ["N(-d1)", f"{normal(-d1):.5f}"],
    ["行使価格の側", f"{strike_side:.2f}"], ["株価の側", f"{stock_side:.2f}"], ["プットの値段（ポイント）", f"{strike_side - stock_side:.2f}"],
    ["1枚の保険料（ドル）", f"{POINT * (strike_side - stock_side):.0f}"], ["株の額に対する割合%", f"{100 * p:.2f}"],
]
for name, value in steps:
    print(f"  {name}: {value}")
write_csv(OUT / "worked_example.csv", ["手順", "値"], steps)

write_csv(OUT / "payoff_at_expiry.csv", ["満期の株価%", "株の損益ドル", "保険金ドル", "保険料ドル", "合計ドル", "株の額に対して%"],
          [[x, f"{contract * x / 100:.0f}", f"{contract * max(-DOWN - x / 100, 0):.0f}", f"{-contract * p:.0f}",
            f"{contract * (x / 100 + max(-DOWN - x / 100, 0) - p):.0f}", f"{100 * (x / 100 + max(-DOWN - x / 100, 0) - p):.1f}"] for x in (20, 0, -10, -15, -20, -30, -40)])

write_csv(OUT / "by_strike.csv", ["行使価格（何%下）", "保険料%", "1枚の保険料ドル", "満期の最大損失%"],
          [[down, f"{100 * (q := premium(down / 100)):.2f}", f"{contract * q:.0f}", f"{down + 100 * q:.1f}"] for down in (5, 10, 15, 20)])

print("実験1 期間を変える")
write_csv(OUT / "exp1_by_period.csv", ["期間（日）", "保険料%", "1枚の保険料ドル", "1年続けた場合の目安%"],
          [[days, f"{100 * (q := premium(days=days)):.2f}", f"{contract * q:.0f}", f"{100 * q * 365 / days:.1f}"] for days in (30, 90, 180, 365)])

print("実験2 買う日のVIXを変える（VIX3Mは推定）")
write_csv(OUT / "exp2_by_vix.csv", ["VIX", "1年の保険料%"], [[v, f"{100 * premium(vix=v / 100, vix3m=None):.2f}"] for v in range(10, 81)])

print("実験3 買って3か月後に、株価とVIXが動いていたら")
write_csv(OUT / "exp3_before_expiry.csv", ["その時の株価%", "その時のVIX", "プットの値段%", "株とプットの合計の損益%"],
          [[x, v, f"{100 * (q := premium(days=DAYS - 91, move=x / 100, vix=v / 100, vix3m=None)):.1f}", f"{x + 100 * (q - p):.1f}"] for x in (-10, -20, -30, -40) for v in (30, 45, 60)])
