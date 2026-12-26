"""実データの読み込み。価格ファイルはリポジトリに含めていない（置き方は data/README.md）。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import HERE, INIT_LONG, INIT_SHORT

DATA = Path(os.environ.get("LAB15_DATA_DIR", HERE / "data"))
FF = DATA / "F-F_Research_Data_Factors_daily.csv"


def _fx_file(pair: str) -> Path:
    """為替の1時間足は lab_14 と同じファイル。data/ になければ lab_14/data を読む。"""
    p = DATA / f"{pair}60.csv"
    return p if p.exists() else HERE.parent / "lab_14/data" / p.name


@dataclass
class Series:
    key: str
    name: str
    r: pd.Series  # 日次リターン（米国株は短期金利を引いた超過リターン）
    init: int
    note: str

    @property
    def x(self) -> np.ndarray:
        return self.r.values[:, None]

    @property
    def ppy(self) -> np.ndarray:
        """その日までの1年間の営業日数。土曜の取引や年中無休の市場でも、年率換算がずれない。"""
        days = self.r.index.values
        lo = np.searchsorted(days, days - np.timedelta64(365, "D"), side="right")
        n = (np.arange(len(days)) - lo + 1).astype(float)
        first = int(np.searchsorted(days, days[0] + np.timedelta64(365, "D")))
        n[:first] = n[min(first, len(n) - 1)]  # 最初の1年は数えきれないので、1年たった時点の値を使う
        return n


def _yahoo(path: Path) -> pd.Series:
    s = pd.read_csv(path, index_col=0, parse_dates=True)["close"].astype(float).dropna()
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s.pct_change().dropna()


def _fx_close(pair: str) -> pd.Series:
    """1時間足（UTC）から、NY 17時を1日の終わりとする終値を作る（lab_14 と同じ時刻の扱い）。"""
    d = pd.read_csv(_fx_file(pair), sep="\t", header=None, names=["t", "o", "h", "l", "c", "v"])
    utc = pd.DatetimeIndex(pd.to_datetime(d["t"])).tz_localize("UTC")
    d.index = utc.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    d = d.sort_index()
    d = d[d.index.dayofweek < 5]
    g = d["c"].groupby(d.index.normalize())
    return g.last()[g.size() >= 12]  # 半日に満たない日（祝日の端数）は除く


def us_market() -> Series:
    d = pd.read_csv(FF, skiprows=4, header=0, names=["d", "mkt", "smb", "hml", "rf"])
    d["d"] = d["d"].astype(str).str.strip()
    d = d[d["d"].str.fullmatch(r"\d{8}")]
    r = pd.Series(d["mkt"].astype(float).values / 100, pd.to_datetime(d["d"].values))["1928":"2025"]
    return Series("us", "米国株（市場全体）", r, INIT_LONG, "配当込み、短期金利を引いた超過リターン")


def sp500() -> Series:
    r = pd.read_csv(DATA / "sp500_daily.csv", index_col=0, parse_dates=True)["exret"]
    return Series("sp500", "S&P 500", r, INIT_LONG, "配当込み、短期金利を引いた超過リターン")


def sp500_price() -> Series:
    return Series("sp500_price", "S&P 500（価格のみ）", _yahoo(DATA / "GSPC.csv"), INIT_LONG, "配当・金利を含まない")


def vix() -> pd.Series:
    s = pd.read_csv(DATA / "vix_1d.csv", index_col=0, parse_dates=True)["close"].astype(float).dropna()
    s.index = pd.DatetimeIndex(s.index).normalize()
    return s / 100


def others() -> list[Series]:
    usdjpy, eurusd, audusd = (_fx_close(p) for p in ("USDJPY", "EURUSD", "AUDUSD"))
    ret = lambda s: s.pct_change().dropna()
    return [
        Series("qqq", "NASDAQ100（QQQ）", _yahoo(DATA / "qqq_1d.csv"), INIT_SHORT, "価格のみ"),
        Series("dax", "DAX", _yahoo(DATA / "GDAXI.csv"), INIT_SHORT, "指数の性質上、配当込み。金利は引かない"),
        Series("usdjpy", "ドル円", ret(usdjpy), INIT_SHORT, "1時間足から作成。金利差を含まない"),
        Series("eurusd", "ユーロドル", ret(eurusd), INIT_SHORT, "1時間足から作成。金利差を含まない"),
        Series("audjpy", "豪ドル円", ret((audusd * usdjpy).dropna()), INIT_SHORT, "豪ドル米ドル×ドル円。金利差を含まない"),
        Series("btc", "ビットコイン", _yahoo(DATA / "btc-usd_1d.csv"), INIT_SHORT, "土日を含む"),
    ]


FILES = {"米国株（市場全体）": FF, "S&P 500": DATA / "sp500_daily.csv", "S&P 500（価格のみ）": DATA / "GSPC.csv",
         "NASDAQ100（QQQ）": DATA / "qqq_1d.csv", "DAX": DATA / "GDAXI.csv", "ビットコイン": DATA / "btc-usd_1d.csv",
         "VIX": DATA / "vix_1d.csv", "ドル円（1時間足）": _fx_file("USDJPY"), "ユーロドル（1時間足）": _fx_file("EURUSD"),
         "豪ドル米ドル（1時間足）": _fx_file("AUDUSD"), "ユーロ円（1時間足）": _fx_file("EURJPY")}
