"""検証スクリプト共通の定数と小道具。

記事「なぜ、これほど明確なトレンドを予測できないのか？」の前提をそのまま定数にしている。
記事の drift.py / run.py は手元にないため、ここでは本文の記述だけから独立に組み立てる。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import norm  # noqa: E402

DAYS = 252  # 年間営業日
HOURS_PER_DAY = 6.5
MIN_PER_YEAR = int(DAYS * HOURS_PER_DAY * 60)  # 98,280

MU = 0.08  # 年率ドリフト
SIGMA = 0.18  # 年率ボラティリティ

OUT = Path(__file__).resolve().parent / "results"
OUT.mkdir(exist_ok=True)

# 図の色（記事の配色に寄せる）
C_BLUE = "#155263"
C_ORANGE = "#c0501f"
C_GRAY = "#6b7a8a"
C_LIGHT = "#cfdde3"

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 140,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "font.size": 10,
        "font.family": ["Hiragino Sans", "Noto Sans CJK JP", "YuGothic", "Arial Unicode MS", "DejaVu Sans"],
        "axes.unicode_minus": False,
    }
)


def phi(x):
    return norm.cdf(x)


def binom_se(p: float, n: int) -> float:
    return float(np.sqrt(p * (1 - p) / n))


def save(fig, name: str):
    path = OUT / name
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    print(f"  -> {path.relative_to(OUT.parent)}")


def check(label: str, article, mine, tol, unit: str = ""):
    """記事の値と検証値を比べて1行で表示し、(label, article, mine, ok) を返す。"""
    ok = abs(article - mine) <= tol
    mark = "OK " if ok else "NG "
    print(f"  [{mark}] {label:<42s} 記事 {article:>12.5g}{unit}  検証 {mine:>12.5g}{unit}")
    return label, article, mine, ok
