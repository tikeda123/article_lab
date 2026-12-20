"""lab_14 共通の設定：市場、費用、スワップ、データの読み込み、描画。"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
DATA = Path(os.environ.get("LAB14_DATA_DIR", HERE / "data"))

PAIRS = ("USDJPY", "EURUSD", "EURJPY", "AUDUSD")
TIMEFRAMES = ("1h", "4h", "1d")
TF_JA = {"1h": "1時間足", "4h": "4時間足", "1d": "日足"}
PIP = {"USDJPY": 0.01, "EURJPY": 0.01, "EURUSD": 0.0001, "AUDUSD": 0.0001}

SPLIT = pd.Timestamp("2018-01-01")  # 前半（〜2017年）と後半（2018年〜）の境目
DAYS_PER_YEAR = 260

# 費用の仮定。往復の pips（スプレッド＋すべり）。
COST_BASE = 0.6
COST_WIDE = 2.1
# NY 17時をサーバー時刻の 0時とし、スプレッドが大きく広がる 0〜1時台は売買しない。
FIRST_TRADE_HOUR = 2
# スワップの業者マージン（年率）。買い・売りのどちらにもかかる。
SWAP_MARGIN = 0.01

# 政策金利（公表値）。米国は FF 金利の誘導目標の中央、日本は日銀の政策金利。
US_RATE = [
    ("2008-12-16", 0.125), ("2015-12-17", 0.375), ("2016-12-15", 0.625), ("2017-03-16", 0.875),
    ("2017-06-15", 1.125), ("2017-12-14", 1.375), ("2018-03-22", 1.625), ("2018-06-14", 1.875),
    ("2018-09-27", 2.125), ("2018-12-20", 2.375), ("2019-08-01", 2.125), ("2019-09-19", 1.875),
    ("2019-10-31", 1.625), ("2020-03-04", 1.125), ("2020-03-16", 0.125), ("2022-03-17", 0.375),
    ("2022-05-05", 0.875), ("2022-06-16", 1.625), ("2022-07-28", 2.375), ("2022-09-22", 3.125),
    ("2022-11-03", 3.875), ("2022-12-15", 4.375), ("2023-02-02", 4.625), ("2023-03-23", 4.875),
    ("2023-05-04", 5.125), ("2023-07-27", 5.375), ("2024-09-19", 4.875), ("2024-11-08", 4.625),
    ("2024-12-19", 4.375), ("2025-09-18", 4.125), ("2025-10-30", 3.875), ("2025-12-11", 3.625),
]
JP_RATE = [
    ("2008-12-19", 0.10), ("2016-02-16", -0.10), ("2024-03-21", 0.10), ("2024-08-01", 0.25),
    ("2025-01-27", 0.50), ("2025-12-22", 0.75),
]

# 図の色（lab_13 に合わせる）
C_BLUE = "#155263"
C_ORANGE = "#c0501f"
C_GREEN = "#3a9a78"
C_GRAY = "#6b7a8a"
C_LIGHT = "#cfdde3"

_INSTALLED = {f.name for f in font_manager.fontManager.ttflist}
_FONTS = ["Hiragino Sans", "Noto Sans CJK JP", "YuGothic", "Arial Unicode MS", "DejaVu Sans"]

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 140,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.alpha": 0.25,
        "font.size": 10,
        "font.family": [f for f in _FONTS if f in _INSTALLED],
        "axes.unicode_minus": False,
    }
)


@dataclass
class Market:
    """1時間足と、売買にかかる費用。時刻はサーバー時刻（NY 17時 = 0時）。"""

    pair: str
    index: pd.DatetimeIndex
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    half_cost: float  # 片道の費用（価格）
    swap_long: np.ndarray  # その足の始値から次の足の始値まで持った時のスワップ（比率）
    swap_short: np.ndarray

    def __len__(self) -> int:
        return len(self.index)

    @property
    def day(self) -> np.ndarray:
        return (self.index.normalize() - pd.Timestamp("2000-01-01")).days.values


def data_path(pair: str) -> Path:
    return DATA / f"{pair}60.csv"


def has_data() -> bool:
    return all(data_path(p).exists() for p in PAIRS)


def require_data() -> None:
    if not has_data():
        sys.exit(f"価格データがありません: {DATA}\n置き方は lab_14/data/README.md を見てください。")


def step_rate(table: list[tuple[str, float]], index: pd.DatetimeIndex) -> np.ndarray:
    s = pd.Series([r / 100 for _, r in table], pd.to_datetime([d for d, _ in table]))
    return s.reindex(s.index.union(index)).ffill().reindex(index).values


def load_market(pair: str, cost: float = COST_BASE) -> Market:
    """MT4形式の1時間足（UTC、タブ区切り、ヘッダーなし）を読み、サーバー時刻に直す。"""
    d = pd.read_csv(data_path(pair), sep="\t", header=None, names=["time", "open", "high", "low", "close", "volume"])
    utc = pd.DatetimeIndex(pd.to_datetime(d["time"])).tz_localize("UTC")
    d.index = utc.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    d = d.sort_index()
    d = d[d.index.dayofweek < 5]
    days = (d.index.normalize() - pd.Timestamp("2000-01-01")).days.values
    held = np.r_[np.diff(days), 0] / 365  # 次の足までにまたぐ日数
    # 金利差を入れるのは USDJPY だけ。ほかの市場は業者マージンの負担だけとする。
    if pair == "USDJPY":
        gap = step_rate(US_RATE, d.index) - step_rate(JP_RATE, d.index)
        gap = np.r_[gap[1:], gap[-1]]
    else:
        gap = np.zeros(len(d))
    return Market(
        pair, d.index, *(d[k].values for k in ("open", "high", "low", "close")),
        half_cost=cost * PIP[pair] / 2,
        swap_long=(gap - SWAP_MARGIN) * held,
        swap_short=(-gap - SWAP_MARGIN) * held,
    )


def save(fig, name: str) -> None:
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  -> results/{name}")


def read_summary() -> pd.DataFrame:
    """v01 が書き出した正本の集計。価格データがなくても読める。"""
    path = OUT / "v01_summary.csv"
    if not path.exists():
        sys.exit("results/v01_summary.csv がありません。先に v01_simulate.py を実行してください。")
    return pd.read_csv(path)


def check(label: str, expected: float, actual: float, tol: float) -> bool:
    ok = abs(expected - actual) <= tol
    print(f"  [{'OK ' if ok else 'NG '}] {label:<46s} 期待 {expected:>10.4g}  計算 {actual:>10.4g}")
    return ok
