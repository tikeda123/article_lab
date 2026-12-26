# 入力データ / Input data

価格データは再配布権を確認できていないため、このフォルダーには含めていない。`.gitignore` で `data/*.csv` を除外している。
The price files are not included, because redistribution rights have not been confirmed. `data/*.csv` is git-ignored.

別の場所にある場合は、環境変数 `LAB15_DATA_DIR` でフォルダーを指定する。
Set `LAB15_DATA_DIR` to read them from another folder.

## 置くファイル / Files

| ファイル / File | 内容 / Content | 入手先 / Source | 使う列 / Columns used |
|---|---|---|---|
| `F-F_Research_Data_Factors_daily.csv` | 米国株（市場全体） / US stock market | [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), "Fama/French 3 Factors [Daily]"（CRSP 202610版 / CRSP 202610 release） | `Mkt-RF`, `RF`（%） |
| `sp500_daily.csv` | S&P 500、配当込みの超過リターン / excess total return | 自作。下の説明 / Built as described below | `date`, `exret` |
| `GSPC.csv` | S&P 500、価格のみ / price only | Yahoo Finance `^GSPC` | 1列目が日付 / date first, `close` |
| `GDAXI.csv` | DAX | Yahoo Finance `^GDAXI` | 同上 / same |
| `qqq_1d.csv` | NASDAQ100（QQQ） | Yahoo Finance `QQQ` | 同上 / same |
| `btc-usd_1d.csv` | ビットコイン / Bitcoin | Yahoo Finance `BTC-USD` | 同上 / same |
| `vix_1d.csv` | VIX | Yahoo Finance `^VIX` | 同上 / same |
| `USDJPY60.csv`, `EURUSD60.csv`, `AUDUSD60.csv`, `EURJPY60.csv` | 為替の1時間足 / hourly FX bars | [lab_14](../../lab_14/data/README.md) と同じファイル。ここになければ `lab_14/data/` を読む / Same files as lab_14, read from `lab_14/data/` if absent here | lab_14 と同じ / as in lab_14 |
| `jpy=x_1d.csv`, `eurusd=x_1d.csv`, `audjpy=x_1d.csv` | 為替の日足（照合だけ。なくてもよい） / daily FX, optional, audit only | Yahoo Finance | 1列目が日付 / date first, `close` |

`sp500_daily.csv` は、1988年以降は `^SP500TR` の日次リターン、それより前は `^GSPC` の日次リターンにShillerの月次配当の日割りを足したもの。どちらも、FREDの `DTB3`（3か月物の米国債利回り）の日割り（÷252）を引いて `exret` とする。
`sp500_daily.csv` uses daily returns of `^SP500TR` from 1988 and, before that, `^GSPC` returns plus Shiller's monthly dividend spread over days. The daily share (÷252) of FRED `DTB3`, the three-month Treasury bill rate, is subtracted to give `exret`.

正本の結果に使ったファイルの期間と行数は `results/v01_data_audit.csv`、SHA-256 は `results/v01_sha256.csv` にある。提供元はデータを後から改訂するので、取り直すと数字は完全には一致しない。
`results/v01_data_audit.csv` records the period and day count, and `results/v01_sha256.csv` the SHA-256, of the files behind the canonical results. Providers revise their data, so a fresh download will not match exactly.
