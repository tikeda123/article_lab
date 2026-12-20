"""v01: 13手法 × 3つの足 × 4市場 = 156通りを、費用込みで計算する（正本の集計を作る）。"""
from __future__ import annotations

import hashlib

import pandas as pd

from common import OUT, PAIRS, SPLIT, TF_JA, data_path, load_market, require_data
from engine import simulate

require_data()
audit = []
for pair in PAIRS:
    m, raw = load_market(pair), data_path(pair).read_bytes()
    audit.append({
        "pair": pair, "bars_used": len(m), "first_bar": m.index[0], "last_bar": m.index[-1],
        "high_low_errors": int(((m.high < m.low) | (m.high < m.close) | (m.low > m.close)).sum()),
        "duplicate_times": int(m.index.duplicated().sum()), "sha256": hashlib.sha256(raw).hexdigest(),
    })
audit = pd.DataFrame(audit)
audit.to_csv(OUT / "v01_data_audit.csv", index=False)
print("入力データ（サーバー時刻、平日のみ）\n" + audit.drop(columns="sha256").to_string(index=False))

s = simulate()
s.to_csv(OUT / "v01_summary.csv", index=False, float_format="%.4f")
lost = (s["final"] < 100).sum()
print(f"\n全体：{len(s)}通り、売買 {s['trades'].sum():,}回")
print(f"  資金が減った：{lost}通り（{lost / len(s):.0%}）、100万円の中央値：{s['final'].median():.1f}万円")
print(f"  年率がプラス：{(s['annual'] > 0).sum()}、t > 1.96：{(s['t'] > 1.96).sum()}、t < -1.96：{(s['t'] < -1.96).sum()}")
for label, row in (("最高", s.loc[s["final"].idxmax()]), ("最低", s.loc[s["final"].idxmin()])):
    print(f"  {label}：{row['pair']} {TF_JA[row['timeframe']]} {row['method']} {row['final']:.0f}万円（年率 {row['annual']:+.1f}%、t {row['t']:.1f}）")
print(f"  前半は {SPLIT.year - 1}年まで、後半は {SPLIT.year}年から")
