"""lab_15 共通の設定と描画。数値は README の「固定した設定」と対応する。"""
from __future__ import annotations

import os

# 並列はプロセス単位で行うので、行列計算のスレッドは1つに抑える（numpy より先に設定する）
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_k, "1")

from pathlib import Path  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

H = 21  # 1期間の営業日数
HAR_WINDOWS = (5, 21, 63)  # 予測に使う過去のボラティリティの日数
INIT_LONG = 1000  # 最初の推定期間（米国株、人工市場）
INIT_SHORT = 750  # 最初の推定期間（他市場）
YEAR_ROWS = 252  # 「1年ボラティリティ」に使う行数

TARGET_VOL = 0.15  # 保有比率 = 15% ÷ 予測ボラティリティ
CAP = 1.0  # 上限100%（借入なし）
BAND = 0.10  # 10ポイントを超えてずれたときだけ動かす
COST = 0.0005  # 片道0.05%

N_FLIP = 2000  # 符号反転・並べ替えの回数
N_BOOT = 5000  # ブロック・ブートストラップの回数
BLOCK = 21  # ブロックの長さ（日）
RISK_CUT = 0.30  # 実験3b：1年ボラティリティの最大÷最小が、固定保有より30%以上小さい
SEED = 20261226
WORKERS = max(1, min(6, (os.cpu_count() or 2) - 2))

C_BLUE, C_ORANGE, C_INK, C_GRAY, C_BAND = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#dcdbd7"
_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({
    "savefig.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "axes.edgecolor": "#c3c2b7", "axes.labelcolor": C_GRAY, "xtick.color": C_GRAY, "ytick.color": C_GRAY,
    "grid.color": "#e6e5e0", "grid.linewidth": 0.8, "font.size": 10, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.unicode_minus": False,
    "font.family": [f for f in ("Hiragino Sans", "Noto Sans CJK JP", "DejaVu Sans") if f in _have],
})


def save(fig, name: str) -> None:
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> results/{name}")


def judge(label: str, value: float, lo: float, hi: float, fmt: str = "+.3f") -> dict:
    """値が範囲に入るかを1行で表示し、記録用の dict を返す。"""
    ok = bool(lo <= value <= hi)
    print(f"  [{'OK ' if ok else 'NG '}] {label}： {value:{fmt}}（合格 {lo:{fmt}} 〜 {hi:{fmt}}）")
    return {"条件": label, "値": value, "下限": lo, "上限": hi, "合格": ok}
