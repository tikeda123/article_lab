"""v01: データの照合。期間、欠損、土曜、年間営業日数、別系列との一致、ファイルの SHA-256 を記録する。"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from common import OUT
from data import DATA, FILES, _yahoo, others, sp500, sp500_price, us_market

us, sp, px, mk = us_market(), sp500(), sp500_price(), others()
rows = []
for s in [us, sp, px, *mk]:
    r = s.r
    gap = np.diff(r.index.values).astype("timedelta64[D]").astype(int)
    per_year = r.groupby(r.index.year).size().iloc[1:-1]
    worst = r.abs().idxmax()
    assert r.index.is_monotonic_increasing and r.index.is_unique and np.isfinite(r.values).all(), s.name
    rows.append({"系列": s.name, "開始": r.index[0].date(), "終了": r.index[-1].date(), "日数": len(r),
                 "年間営業日数 最小": per_year.min(), "年間営業日数 最大": per_year.max(), "土曜": int((r.index.dayofweek == 5).sum()),
                 "変化0の日": int((r == 0).sum()), "最長の間隔（日）": gap.max(), "年率ボラ": r.std() * np.sqrt(per_year.mean()),
                 "最大の変動": f"{worst.date()} {r[worst]:+.1%}", "内容": s.note})
t = pd.DataFrame(rows)
t.to_csv(OUT / "v01_data_audit.csv", index=False)
print(t.drop(columns="内容").to_string(index=False, float_format=lambda v: f"{v:.3f}"))

print("\n別系列との照合")
j = pd.concat([us.r, sp.r], axis=1, keys=["us", "sp"]).loc[sp.r.index[0]:sp.r.index[-1]]
print(f"  米国株（市場全体）と S&P 500： 片方にしかない日 {int(j.isna().any(axis=1).sum())}日、日次相関 {j.corr().iloc[0, 1]:.3f}、"
      f"年率平均 {j['us'].mean() * 252:.1%} と {j['sp'].mean() * 252:.1%}")
sat = us.r[us.r.index.dayofweek == 5]
print(f"  米国株の土曜の取引： {len(sat)}日、最後は {sat.index[-1].date()}。1928〜51年は年平均 {us.r['1928':'1951'].groupby(lambda d: d.year).size().mean():.0f}日、"
      f"1953年以降は {us.r['1953':].groupby(lambda d: d.year).size().mean():.0f}日")
aud = next(s for s in mk if s.key == "audjpy").r
for name, mine, f in (("豪ドル円", aud, "audjpy=x"), ("ドル円", mk[2].r, "jpy=x"), ("ユーロドル", mk[3].r, "eurusd=x")):
    p = DATA / f"{f}_1d.csv"
    if not p.exists():  # 照合用のYahoo日足は、なくてもほかの検証は動く
        print(f"  {name}： {p.name} がないため、照合を飛ばす")
        continue
    y = _yahoo(p)["2010":]
    c = [pd.concat([mine, y.shift(k)], axis=1).dropna().corr().iloc[0, 1] for k in (0, -1)]
    print(f"  {name}： Yahoo日足との日次相関 同じ日付 {c[0]:.2f}、Yahooを1日前にずらすと {c[1]:.2f}（Yahooの日付が1日遅れている）")
print(f"  日付の確認： ドル円 2016-06-24（英国の国民投票の翌日） {mk[2].r['2016-06-24']:+.1%}、2022-11-10（米CPI） {mk[2].r['2022-11-10']:+.1%}")

sha = pd.DataFrame([{"データ": k, "ファイル": p.name, "SHA-256": hashlib.sha256(p.read_bytes()).hexdigest()} for k, p in FILES.items()])
sha.to_csv(OUT / "v01_sha256.csv", index=False)
print(f"\nSHA-256 を記録： {len(sha)}ファイル（results/v01_sha256.csv）")
