"""v02: ドル円の日足で 100万円を運用した場合の推移。"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import C_BLUE, C_GRAY, C_GREEN, C_ORANGE, OUT, load_market, require_data, save
from engine import hourly_pnl, positions, summarize, to_daily

require_data()
m = load_market("USDJPY")
pick = {"ゴールデンクロス 50/200": C_BLUE, "MACD 12/26/9": C_ORANGE, "RSI 30/70": C_GREEN}
w = {n: pos for n, tf, pos in positions(m) if tf == "1d" and n in pick}
w["ドルを買って持つだけ"] = np.ones(len(m))

rows, curves = [], {}
for name, pos in w.items():
    r = summarize(m, pos) if name in pick else None
    daily = to_daily(m, hourly_pnl(m, pos))
    curves[name] = 100 * (1 + daily).cumprod()
    eq = curves[name]
    rows.append({
        "method": name, "trades": r["trades"] if r else 1, "win_rate": r["win_rate"] if r else np.nan,
        "annual": daily.mean() * 26000, "max_drawdown": (eq / np.maximum.accumulate(np.maximum(eq, 100)) - 1).min() * 100,
        "peak": eq.max(), "peak_date": eq.idxmax().date(), "final": eq.iloc[-1],
    })
t = pd.DataFrame(rows)
t.to_csv(OUT / "v02_usdjpy_daily.csv", index=False, float_format="%.4f")
print("USDJPY 日足、100万円、借入なし、費用・スワップ込み\n" + t.round(1).to_string(index=False))

fig, ax = plt.subplots(figsize=(10, 4.8))
ends = sorted(((c.iloc[-1], n) for n, c in curves.items()))
label_y = []
for y, _ in ends:
    label_y.append(max(y, label_y[-1] + 9) if label_y else y)
for (y, name), ly in zip(ends, label_y):
    c = curves[name]
    ax.plot(c.index, c, color=pick.get(name, C_GRAY), lw=1.8)
    ax.annotate(f"{name.split(' ')[0]} {y:.0f}万円", (c.index[-1], y), (c.index[-1] + pd.Timedelta(days=80), ly), va="center", fontsize=9.5,
                annotation_clip=False, arrowprops={"arrowstyle": "-", "color": "#c9c9c4", "lw": 0.7})
ax.axhline(100, color="#999999", lw=0.8)
ax.set(ylabel="万円", xlim=(pd.Timestamp("2010-01-01"), curves["RSI 30/70"].index[-1]))
ax.set_title("ドル円の日足で100万円を運用した場合（費用・スワップ込み）", loc="left")
save(fig, "v02_usdjpy_equity.png")
