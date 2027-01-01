# 入力データ / Input data

S&P 500、VIX、VIX3Mの過去データは、権利者の同意なしに再配布できないため、このリポジトリには入れていない。次のスクリプトが、公式の配布元から取得して `market.csv` を作る。

Historical S&P 500, VIX, and VIX3M data may not be redistributed without the owners' consent, so they are not in this repository. This script downloads them from the official sources and builds `market.csv`.

```bash
python3 lab_16/get_data.py
```

取得したファイルは `.gitignore` で除外している。自分の学習と研究だけに使い、再配布しないこと。利用条件は、それぞれの配布元で確かめる。

The downloaded files are git-ignored. Use them only for your own study and research, and do not redistribute them. Check the terms at each source.

## 取得するファイル / Downloaded files（`data/raw/`）

| ファイル / File | 内容 / Content | 取得元 / Source | 権利者 / Owner |
|---|---|---|---|
| `SPX_History.csv` | S&P 500の終値 / S&P 500 close | [Cboe](https://cdn-api.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv) | S&P Dow Jones Indices |
| `VIX_History.csv` | VIX（30日分の予想変動率） / 30-day implied volatility | [Cboe](https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv) | Cboe |
| `VIX3M_History.csv` | VIX3M（約3か月分） / about three months | [Cboe](https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VIX3M_History.csv) | Cboe |
| `VXVCLS.csv` | VIX3Mの2007年12月からの値 / VIX3M from December 2007 | [FRED](https://fred.stlouisfed.org/series/VXVCLS) | Cboe |
| `DTB3.csv` | 米国の3か月国債の割引率 / 3-month Treasury bill discount rate | [FRED](https://fred.stlouisfed.org/series/DTB3) | 米連邦準備制度 / Federal Reserve |
| `sp500_dividend.csv` | S&P 500の配当（月次） / monthly dividends | [datasets/s-and-p-500](https://github.com/datasets/s-and-p-500) | Robert Shillerのデータを元にした公開データ / based on Robert Shiller's data |

自動で取得できない時は、表示されたアドレスをブラウザーで開き、上の名前で `data/raw/` に保存してから、もう一度実行する。

If a download fails, open the printed address in a browser, save the file in `data/raw/` under the name above, and run the script again.

## 作るファイル / Generated file（`data/market.csv`）

1990-01-02〜2026-11-30の9,295営業日 / 9,295 trading days.

| 列 / Column | 内容 / Content |
|---|---|
| `date` | 日付 / date |
| `close` | S&P 500の終値（配当なし） / close, without dividends |
| `vix` | VIXの終値 / VIX close |
| `vix3m` | VIX3M。2007-12-03までは `4.8324 + 0.842999 × VIX` で推定 / estimated up to 2007-12-03 |
| `rate` | 3か月国債の利回り（年率、0.05 = 5%）。割引率を利回りに直したもの / annual Treasury bill yield, converted from the discount rate |
| `dividend` | 配当利回り（年率）。その日までの月の最後の値。2026年10月と11月は未発表だったので、9月の値を使う / annual dividend yield, last monthly value; September 2026 is carried into October and November |

配当利回りは、実際にはその月より後に発表される。売買の判断には使っていないが、プットの値段の計算には入っている。

Dividend yields are actually published after the month they refer to. They are not used for any trading decision, but they do enter the put price.

配布元が過去の値を直すと、結果が少し変わることがある。`v01_data_check.py` が、記事で使ったデータと同じかどうかを表示する。

Results can change slightly if a source revises its past values. `v01_data_check.py` reports whether your data match the data used in the article.
