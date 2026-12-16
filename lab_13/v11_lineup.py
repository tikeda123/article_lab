"""理解のための実験11: 「どれがドリフトありか」当てるラインナップ・テスト。

8本のチャートのうち1本だけに年率8%のドリフトを入れ（ボラは全て18%）、
「いちばん上がっているもの」を選んだときの正答率を、観測年数ごとに測る。
目で見る判断の上限は「最終リターンが最大のものを選ぶ」と同じ情報しか使えないので、
これが「チャートを見てドリフトを当てる」ことの正答率の目安になる（当てずっぽうは 1/8 = 12.5%）。

図の左は1年分のラインナップ例。答えは標準出力に表示する（先に図だけ見て当ててみる）。
"""
from __future__ import annotations

import numpy as np

from common import C_BLUE, C_GRAY, DAYS, MU, SIGMA, plt, save

K = 8
rng = np.random.default_rng(8)

# ---- 正答率（観測年数ごと）
years = np.array([0.25, 0.5, 1, 2, 3, 5, 10, 20, 40])
acc = []
for T in years:
    sims = 200_000
    z = rng.standard_normal((sims, K)) * SIGMA * np.sqrt(T)
    z[:, 0] += MU * T  # 0番がドリフトあり
    acc.append(np.mean(np.argmax(z, axis=1) == 0))
print("=== 8本から「いちばん上がっている1本」を選んで、ドリフトありを当てる確率 ===")
for T, a in zip(years, acc):
    print(f"  {T:>5}年: {a:6.1%}（当てずっぽう 12.5%）")

# ---- ラインナップの図（1年）
answer = int(rng.integers(K))
fig = plt.figure(figsize=(14, 5.2))
gs = fig.add_gridspec(2, 6)
for k in range(K):
    ax = fig.add_subplot(gs[k // 4, k % 4])
    r = rng.normal(0, SIGMA / np.sqrt(DAYS), DAYS)
    if k == answer:
        r += MU / DAYS
    ax.plot(100 * np.exp(np.cumsum(r)), color=C_BLUE, lw=1)
    ax.set_title(f"({chr(65 + k)})", fontsize=9)
    ax.set_xticks([])
    ax.tick_params(labelsize=7)
ax = fig.add_subplot(gs[:, 4:])
ax.semilogx(years, np.array(acc) * 100, "o-", color=C_BLUE)
ax.axhline(100 / K, color=C_GRAY, ls="--", lw=1, label="当てずっぽう（12.5%）")
ax.set_xlabel("観測年数（対数）")
ax.set_ylabel("正答率（%）")
ax.set_title("いちばん上がった1本を選んだときの正答率")
ax.legend(fontsize=8)
fig.suptitle("8本のうち1本だけ年率8%のドリフトあり（ボラはすべて18%, 1年分）。どれでしょう？", fontsize=11)
save(fig, "v11_lineup.png")
print(f"\n  図のラインナップの正解: ({chr(65 + answer)})")
