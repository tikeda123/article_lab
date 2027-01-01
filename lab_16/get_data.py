"""市場データを公式の配布元から取得し、計算用の data/market.csv を作る。

使い方（リポジトリのルートから。Python標準ライブラリだけで動く）:
    python3 lab_16/get_data.py            # 取得して作る。取得済みのファイルはそのまま使う
    python3 lab_16/get_data.py --refresh  # 取り直す

S&P 500とVIXのデータは再配布できないため、このリポジトリには入れていない。
取得したファイルは、自分の学習と研究だけに使い、再配布しないこと（data/README.md）。
"""
from __future__ import annotations

import csv
import datetime
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
RAW = DATA / "raw"
MARKET = DATA / "market.csv"
START, END = "1990-01-02", "2026-11-30"  # 記事で使った期間
LAST_DIVIDEND = "2026-09-01"             # 記事を書いた時点で発表されていた、最後の配当

CBOE = "https://cdn-api.cboe.com/api/global/us_indices/daily_prices/"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
SOURCES = {  # ファイル名: (取得元, 1行目にあるはずの列)
    "SPX_History.csv": (CBOE + "SPX_History.csv", "SPX"),
    "VIX_History.csv": (CBOE + "VIX_History.csv", "CLOSE"),
    "VIX3M_History.csv": (CBOE + "VIX3M_History.csv", "CLOSE"),
    "VXVCLS.csv": (FRED + "VXVCLS", "VXVCLS"),
    "DTB3.csv": (FRED + "DTB3", "DTB3"),
    "sp500_dividend.csv": ("https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv", "Dividend"),
}


def download(name: str, refresh: bool) -> str | None:
    """1つ取得する。うまくいかなければ理由を返す。"""
    url, column = SOURCES[name]
    path = RAW / name
    if path.exists() and not refresh:
        print(f"  取得済み {name}")
        return None
    try:
        body = urllib.request.urlopen(url, timeout=60).read()
    except OSError as e:
        return f"{name}: 取得できませんでした（{e}）。\n    ブラウザーで {url} を開き、{path} に保存してから、もう一度実行してください。"
    if column not in body.split(b"\n", 1)[0].decode("utf-8", "replace"):
        return f"{name}: 中身が想定と違います（{column} の列がない）。{url} を確かめてください。"
    path.write_bytes(body)
    print(f"  取得 {name}（{len(body) / 1024:,.0f}KB）")
    return None


def rows(name: str) -> list[dict]:
    with open(RAW / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cboe(name: str, column: str) -> dict[str, float]:
    """日付は 月/日/年 の形"""
    out = {}
    for r in rows(name):
        month, day, year = r["DATE"].split("/")
        out[f"{year}-{month}-{day}"] = float(r[column])
    return out


def fred(name: str) -> dict[str, float]:
    column = name.removesuffix(".csv")
    return {r["observation_date"]: float(r[column]) for r in rows(name) if r[column] not in ("", ".")}


def carry(series: dict[str, float], dates: list[str]) -> list[float | None]:
    """それぞれの日までに発表された、最後の値"""
    keys, out, j, last = sorted(series), [], 0, None
    for d in dates:
        while j < len(keys) and keys[j] <= d:
            last = series[keys[j]]
            j += 1
        out.append(last)
    return out


def build() -> int:
    close = {d: v for d, v in cboe("SPX_History.csv", "SPX").items() if START <= d <= END and datetime.date.fromisoformat(d).weekday() < 5}
    dates = sorted(close)
    vix = carry(cboe("VIX_History.csv", "CLOSE"), dates)
    vix3m = carry({**cboe("VIX3M_History.csv", "CLOSE"), **fred("VXVCLS.csv")}, dates)  # 両方ある日はFREDの値
    vix3m = [v if v is not None else 4.8324 + 0.842999 * x for v, x in zip(vix3m, vix)]  # 2007年12月より前は推定
    discount = [x / 100 for x in carry(fred("DTB3.csv"), dates)]
    rate = [365 * x / (360 - 91 * x) for x in discount]  # 国債の割引率を利回りに直す
    dividend = carry({r["Date"]: float(r["Dividend"]) / float(r["SP500"]) for r in rows("sp500_dividend.csv")
                      if r["Dividend"] and float(r["Dividend"]) > 0 and r["Date"] <= LAST_DIVIDEND}, dates)
    with open(MARKET, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "close", "vix", "vix3m", "rate", "dividend"])
        for z in zip(dates, vix, vix3m, rate, dividend):
            w.writerow([z[0], f"{close[z[0]]:.2f}", f"{z[1]:.2f}", f"{z[2]:.2f}", f"{z[3]:.5f}", f"{z[4]:.5f}"])
    return len(dates)


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    print("市場データを取得します。再配布はできません（data/README.md）。")
    with ThreadPoolExecutor(3) as ex:
        problems = [p for p in ex.map(lambda n: download(n, "--refresh" in sys.argv), SOURCES) if p]
    if problems:
        print("\n" + "\n".join(problems))
        return 1
    print(f"data/market.csv を作りました（{build():,}営業日、{START}〜{END}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
