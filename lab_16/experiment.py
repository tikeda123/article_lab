"""条件を変えて、過去の相場で試す。data/market.csv が必要（先に get_data.py を実行する）。

使い方（リポジトリのルートから）:
    python3 lab_16/experiment.py                         # 記事の条件（15%下・1年）
    python3 lab_16/experiment.py --down 5 10 15 20       # 行使価格を変えて比べる
    python3 lab_16/experiment.py --months 1 3 6 12       # 期間を変えて比べる
    python3 lab_16/experiment.py --vol-up 0 2 4          # プットの値段がモデルより高かった場合
    python3 lab_16/experiment.py --start 2000 --end 2012 # 買う年を絞る

数字を並べると、そのすべての組み合わせを計算する。1回ごとの結果は my_results/ に保存する。
"""
from __future__ import annotations

import argparse
import itertools
import unicodedata

from model import FEE, HERE, buy_every_month, load_market, summarize, write_csv


def number(low: float, high: float, kind=float):
    def check(text: str):
        x = kind(text)
        if not low <= x <= high:
            raise argparse.ArgumentTypeError(f"{low}〜{high} の数を入れてください")
        return x
    return check


def width(text: str) -> int:
    """画面での幅（日本語は2文字分）"""
    return sum(2 if unicodedata.east_asian_width(c) in "FWA" else 1 for c in text)


def right(text: str, n: int) -> str:
    return " " * (n - width(text)) + text


def main() -> None:
    a = argparse.ArgumentParser(description="毎月末に1回ずつプットを買い、満期まで持った結果を調べる")
    a.add_argument("--down", type=number(1, 50), nargs="+", default=[15], metavar="%", help="行使価格。株価の何%%下か（1〜50）")
    a.add_argument("--months", type=number(1, 24, int), nargs="+", default=[12], metavar="か月", help="満期までの月数（1〜24）")
    a.add_argument("--vol-up", type=number(-10, 30), nargs="+", default=[0], metavar="点", help="プットの変動率を、モデルより何点高くするか（-10〜30）")
    a.add_argument("--fee", type=number(0, 50), nargs="+", default=[100 * FEE], metavar="%", help="買う時の費用。保険料の何%%か（0〜50）")
    a.add_argument("--start", type=int, default=1990, metavar="年", help="買う年の始まり")
    a.add_argument("--end", type=int, default=2026, metavar="年", help="買う年の終わり")
    o = a.parse_args()
    m, rows = load_market(), []
    head = ["行使価格", "期間", "変動率", "費用", "回数", "保険料", "最悪 株だけ", "最悪 ＋プット", "平均 株だけ", "平均 ＋プット", "保険金が出た"]
    print("  ".join(right(h, 8 if h == "変動率" else 0) for h in head))
    for down, months, vol_up, fee in itertools.product(o.down, o.months, o.vol_up, o.fee):
        contracts = [c for c in buy_every_month(m, months, down=down / 100, vol_up=vol_up / 100, fee=fee / 100) if o.start <= int(m.date[c.start][:4]) <= o.end]
        if not contracts:
            raise SystemExit("その年に買って満期まで持てる契約がありません。--start と --end を変えてください。")
        s = summarize(contracts)
        cells = [f"{down:g}%下", f"{months}か月", f"{vol_up:+g}点" if vol_up else "そのまま", f"{fee:g}%", str(s["回数"]), f"{s['平均の保険料%']:.2f}%", f"{s['最悪の損益% 株だけ']:+.1f}%",
                 f"{s['最悪の損益% 株＋プット']:+.1f}%", f"{s['平均の損益% 株だけ']:+.1f}%", f"{s['平均の損益% 株＋プット']:+.1f}%", f"{s['保険金が出た割合%']:.1f}%"]
        print("  ".join(right(c, max(width(h), 8 if h == "変動率" else 0)) for c, h in zip(cells, head)))
        rows += [[down, months, vol_up, fee, m.date[c.start], m.date[c.end], f"{c.premium_pct:.2f}", f"{c.stock_return(c.end):.2f}", f"{c.insured_return(c.end):.2f}", int(c.paid)] for c in contracts]
    print("\n損益は満期までの合計で、年率ではない。期間が違う行は、損益の大きさをそのまま比べられない。")
    write_csv(HERE / "my_results/experiment.csv", ["行使価格（何%下）", "期間（月）", "変動率の上乗せ（点）", "費用%", "買った日", "満期", "保険料%", "株だけの損益%", "株＋プットの損益%", "保険金が出た"], rows)


if __name__ == "__main__":
    main()
