"""取得したデータが、記事で使ったものと同じかを確かめる。data/market.csv が必要。"""
from __future__ import annotations

import csv
import hashlib
from itertools import accumulate

from model import MARKET, OUT, load_market, month_ends, write_csv

# 記事で使ったデータの指紋。取得元が過去の値を直すと変わる
ARTICLE_SHA256 = "ed6c2708ac43d23450732dce6bd015db999f8bfa9a634fe07314437315819948"

m = load_market()
digest = hashlib.sha256(MARKET.read_bytes()).hexdigest()
with open(MARKET, encoding="utf-8", newline="") as f:
    blank = sum(v == "" for r in csv.DictReader(f) for v in r.values())
gaps = [b - a for a, b in zip(m.day, m.day[1:])]
peaks = list(accumulate(m.growth, max))
facts = [
    ["営業日の数", len(m.date)], ["最初の日", m.date[0]], ["最後の日", m.date[-1]], ["月末の数", len(month_ends(m))],
    ["空欄の数", blank], ["営業日の間隔の最大（日）", max(gaps)],
    ["S&P 500の最大下落率%（配当込み）", f"{min(100 * (g / top - 1) for g, top in zip(m.growth, peaks)):.1f}"],
    ["market.csv のSHA-256", digest],
]
for name, value in facts:
    print(f"  {name}: {value}")
same = digest == ARTICLE_SHA256
print("[OK ] 記事で使ったデータと同じ" if same else "[NG ] 記事で使ったデータと違う。取得元が過去の値を直した可能性がある。結果が少し変わることがある")
if same:
    write_csv(OUT / "data_check.csv", ["項目", "値"], facts)
