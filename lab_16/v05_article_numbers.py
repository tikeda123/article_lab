"""記事に載せた数字が results/ の結果と同じか、値段のモデルが別の計算と同じかを確かめる。市場データは使わない。"""
from __future__ import annotations

import csv
import sys

from check_prices import DIVIDEND, RATE, SPOT, price
from model import OUT, put_price, vix3m_of

bad = 0


def table(name: str) -> list[dict]:
    with open(OUT / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def same_digits(value: str, article: str) -> str:
    """value を、記事に書いた数字と同じ桁に丸める。数字でなければそのまま返す"""
    try:
        x = float(value)
        float(article)
    except ValueError:
        return value
    x += -1e-9 if x < 0 else 1e-9  # ちょうど半分の時は、0から遠い方へ丸める
    return f"{x:.{len(article.partition('.')[2])}f}"


def check(label: str, got: list[str], article: list[str]) -> None:
    """article には、記事に書いた数字をそのまま並べる"""
    global bad
    ok = len(got) == len(article) and all(same_digits(g, a) == a for g, a in zip(got, article))
    bad += not ok
    print(f"  [{'OK ' if ok else 'NG '}] {label}" + ("" if ok else f"\n        結果 {got}\n        記事 {article}"))


print("値段のモデル（check_prices.py の別の計算と比べる）")
worst = max(abs(put_price(SPOT * move, SPOT * k, days, v, vix3m_of(v), RATE, DIVIDEND) - price("put", SPOT * move, SPOT * k, days, v))
            for move in (0.6, 0.8, 1, 1.2) for k in (0.6, 0.8, 0.85, 0.9, 0.95) for days in (1, 14, 30, 60, 93, 94, 180, 274, 365) for v in (0.09, 0.15, 0.22, 0.35, 0.8))
bad += worst > 1e-8
print(f"  [{'OK ' if worst <= 1e-8 else 'NG '}] 900通りの差の最大 {worst:.1e} ポイント")

print("記事の数字")
step = {r["手順"]: r["値"] for r in table("worked_example.csv")}
check("計算の手順 行使価格と変動率", [step["行使価格 K"], step["使う変動率%"]], ["6243.02", "23.7"])
check("計算の手順 d1からプットの値段まで", [step[k] for k in ("d1", "d2", "N(-d2)", "N(-d1)", "行使価格の側", "株価の側", "プットの値段（ポイント）", "1枚の保険料（ドル）", "株の額に対する割合%")],
      ["0.9406", "0.7034", "0.24090", "0.17346", "1440.46", "1260.45", "180.01", "1800", "2.45"])
pay = table("payoff_at_expiry.csv")
check("満期の損益（ドル）", [r["合計ドル"] for r in pay], ["12889", "-1800", "-9145", "-12817", "-12817", "-12817", "-12817"])
check("満期の損益 株の額に対して%", [r["株の額に対して%"] for r in pay], ["17.5", "-2.5", "-12.5", "-17.5", "-17.5", "-17.5", "-17.5"])
by = table("by_strike.csv")
check("行使価格を変えた時の保険料%（5・10・15・20%下）", [r["保険料%"] for r in by], ["4.8", "3.5", "2.5", "1.7"])
check("行使価格を変えた時の最大損失%", [r["満期の最大損失%"] for r in by], ["9.8", "13.5", "17.5", "21.7"])
period = table("exp1_by_period.csv")
check("実験1 保険料%（30・90・180・365日）", [r["保険料%"] for r in period], ["0.10", "0.57", "1.28", "2.45"])
check("実験1 1年続けた場合の目安%", [r["1年続けた場合の目安%"] for r in period], ["1.2", "2.3", "2.6", "2.5"])
vix = {r["VIX"]: r["1年の保険料%"] for r in table("exp2_by_vix.csv")}
check("実験2 保険料%（VIX 15・80）", [vix["15"], vix["80"]], ["2.0", "10.2"])
check("実験3 合計の損益%（株価4通り × VIX 3通り）", [r["株とプットの合計の損益%"] for r in table("exp3_before_expiry.csv")],
      ["-7.8", "-5.7", "-3.5", "-14.4", "-12.4", "-10.2", "-18.4", "-17.1", "-15.4", "-19.6", "-19.3", "-18.5"])
total = {r["項目"]: r["値"] for r in table("exp4_summary.csv")}
check("実験4 430回のまとめ", list(total.values()), ["430", "3.0", "-43.3", "-17.4", "12.4", "9.9", "20", "0", "33", "7.7", "27", "6.3"])
history = table("exp4_history.csv")
check("実験4 買った月の最初と最後", [history[0]["買った日"][:7], history[-1]["買った日"][:7]], ["1990-01", "2025-10"])
check("実験4 まとめを1回ごとの結果から数え直す", [str(len(history)), min(history, key=lambda r: float(r["株＋プットの損益%"]))["株＋プットの損益%"], str(sum(r["保険金"] == "出た" for r in history)),
                                     str(sum(float(r["株だけの損益%"]) for r in history) / len(history)), str(sum(float(r["株＋プットの損益%"]) for r in history) / len(history))], ["430", "-17.4", "33", "12.4", "9.9"])
for who, bought, numbers in (("株だけ", "2008-02-29", ["-43.3", "-16.6"]), ("株＋プット", "2001-10-31", ["-15.1", "-17.4"])):
    low = min(history, key=lambda r: float(r[f"{who}の損益%"]))
    check(f"実験4 {who}が最悪だった1年", [low["買った日"], low["株だけの損益%"], low["株＋プットの損益%"]], [bought, *numbers])
crash = {(r["年"], r["時点"]): r for r in table("exp5_2008_2020.csv")}
both = lambda year, when: [crash[year, when]["株だけの損益%"], crash[year, when]["株＋プットの損益%"]]
check("実験5 2008年末", both("2008", "満期"), ["-37.0", "-16.0"])
check("実験5 2020年3月23日", [crash["2020", "株が最も下げた日"]["日付"], *both("2020", "株が最も下げた日")], ["2020-03-23", "-30.4", "-12.4"])
check("実験5 2020年末", [*both("2020", "満期"), crash["2020", "満期"]["プットの値段%（最初の株価に対して）"]], ["18.4", "15.5", "0.0"])
print("すべて一致しました" if not bad else f"一致しないものが {bad} 件あります")
sys.exit(bool(bad))
