"""過去の相場で1回だけ買っていたら（記事の実験4と5）。data/market.csv が必要。"""
from __future__ import annotations

from model import OUT, Contract, buy_every_month, load_market, month_ends, summarize, write_csv

m = load_market()

print("実験4 毎月末に1回だけ買い、1年後の満期まで持つ")
contracts = buy_every_month(m)
write_csv(OUT / "exp4_history.csv", ["買った日", "満期", "保険料%", "株だけの損益%", "株＋プットの損益%", "保険金"],
          [[m.date[c.start], m.date[c.end], f"{c.premium_pct:.2f}", f"{c.stock_return(c.end):.2f}", f"{c.insured_return(c.end):.2f}", "出た" if c.paid else ""] for c in contracts])
summary = summarize(contracts)
for name, value in summary.items():
    print(f"  {name}: {value:.1f}" if isinstance(value, float) else f"  {name}: {value}")
write_csv(OUT / "exp4_summary.csv", ["項目", "値"], [[k, f"{v:.2f}" if isinstance(v, float) else v] for k, v in summary.items()])

print("実験5 2007年末と2019年末に1回だけ買う")
end_of = {m.date[i][:7]: i for i in month_ends(m)}
rows = []
for year in (2008, 2020):
    c = Contract(m, end_of[f"{year - 1}-12"], end_of[f"{year}-12"])
    worst = min(range(c.start, c.end + 1), key=c.stock_return)
    for name, i in (("買った日", c.start), ("株が最も下げた日", worst), ("満期", c.end)):
        put = 100 * c.put(i) / c.spot
        rows.append([year, name, m.date[i], f"{c.stock_return(i):.1f}", f"{c.insured_return(i) if i > c.start else 0:.1f}", f"{c.premium_pct if i == c.start else put:.1f}"])
        print("  " + " ".join(map(str, rows[-1])))
write_csv(OUT / "exp5_2008_2020.csv", ["年", "時点", "日付", "株だけの損益%", "株＋プットの損益%", "プットの値段%（最初の株価に対して）"], rows)
