# 入力データ / Input data

価格データは再配布権を確認できていないため、このフォルダーには含めていない。`.gitignore` で `data/*.csv` を除外している。
The price files are not included, because redistribution rights have not been confirmed. `data/*.csv` is git-ignored.

## 置くファイル / Files

`USDJPY60.csv`, `EURUSD60.csv`, `EURJPY60.csv`, `AUDUSD60.csv`

別の場所にある場合は、環境変数 `LAB14_DATA_DIR` でフォルダーを指定する。
Set `LAB14_DATA_DIR` to read them from another folder.

## 形式 / Format

MT4形式の1時間足。タブ区切り、ヘッダーなし、時刻は **UTC**。
MT4-style hourly bars, tab separated, no header, timestamps in **UTC**.

```
YYYY-MM-DD HH:MM<TAB>open<TAB>high<TAB>low<TAB>close<TAB>volume
```

正本の結果に使ったファイルの期間、行数、SHA-256 は `results/v01_data_audit.csv` にある。別の提供元のデータでは、数字は完全には一致しない。
`results/v01_data_audit.csv` records the period, bar count, and SHA-256 of the files behind the canonical results. Data from another provider will not match exactly.
