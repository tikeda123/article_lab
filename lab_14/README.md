# lab_14: Simulating Famous Technical Methods in FX — 4 Markets, 156 Combinations, 16 Years

日本語: [README.ja.md](README.ja.md)

This lab supports the Japanese Qiita article "[有名なテクニカル手法は、費用込みでほとんど利益が出ない ―― FX 4市場・156通りを16年分シミュレーションした結果](https://qiita.com/tikeda123/items/878ae3ff9d30dc46a94a)" (Famous technical methods leave almost no profit after costs). The manuscript is in [article/fx_technical_article_qiita.md](article/fx_technical_article_qiita.md).

Thirteen well-known methods, including the golden cross, MACD, and RSI, are traded mechanically at their textbook settings on hourly, 4-hour, and daily bars in four FX markets (USDJPY, EURUSD, EURJPY, AUDUSD). The lab asks whether any profit is left after spread and swap costs.

This is an educational experiment. It is not investment advice and not a trading signal.

## Layout

| Type | Path |
|---|---|
| Article manuscript | `article/fx_technical_article_qiita.md` |
| Article outline | `article/article_outline.ja.md` |
| Shared settings | `common.py` (markets, costs, policy rates, data loader, plot style) |
| Methods | `methods.py` (13 methods, fixed textbook settings) |
| Trading engine | `engine.py` (bar building, fills, P&L, statistics) |
| Scripts | `v01_simulate.py` through `v11_diagrams.py` |
| Batch runner | `run_all.py` |
| Input data location | `data/` (price files not included, see [data/README.md](data/README.md)) |
| Outputs (figures, CSV, logs) | `results/` |

## Data Dependencies

The lab uses MT4-style hourly bars in UTC, from March/April 2010 to April 2026, about 100,000 bars per market. **The price files are not in this repository, because redistribution rights have not been confirmed.** See [data/README.md](data/README.md) for the format, and `results/v01_data_audit.csv` for the SHA-256 of the files used.

Interest rates are the policy rates published by the Federal Reserve and the Bank of Japan, written in `common.py`.

## Reproduce

From the repository root:

```bash
python3 -m pip install -r lab_14/requirements.txt
python3 lab_14/run_all.py
```

The full run takes about 40 seconds. Without the price files, the runner executes only the scripts that work from the canonical CSVs (v03 to v05, v08 and v11). Japanese chart labels use Hiragino Sans (macOS) or Noto Sans CJK JP (Linux).

## Trading Rules

| Item | Rule |
|---|---|
| Decision and fill | Decide on the bar close, trade at the next bar open, no leverage |
| Clock | 17:00 New York is hour 0. No trades in hours 0 and 1, when spreads widen sharply; orders wait until hour 2 |
| Cost | Fixed 0.6 pips round trip (spread and slippage); 2.1 pips as the wide case |
| Swap | USDJPY: policy-rate gap minus 1% a year. Other markets: a 1% a year burden on both sides |
| Period split | First half to 2017, second half from 2018 |

Costs and swaps are assumptions and differ from any actual broker.

| Method | Buy condition (sell is the mirror image) |
|---|---|
| Golden cross 50/200, 25/75, short cross 5/20 | Short average above long average; always in the market |
| MACD 12/26/9 | MACD above signal; always in the market |
| RSI 30/70 (14) | Buy below 30; hold until the opposite signal |
| Stochastics 14/3/3 | Buy when %K crosses above %D below 20; hold until the opposite signal |
| Bollinger reversal 20/2σ | Buy at or below −2σ; exit at the middle band |
| Bollinger trend 20/2σ | Buy at or above +2σ; exit at the middle band |
| Ichimoku 9/26/52 | Long only while all three bullish conditions hold |
| Breakout 20/10 | Buy above the 20-bar high; exit below the 10-bar low |
| Parabolic SAR 0.02/0.2 | Standard rule; always in the market |
| DMI/ADX 14 | Long while ADX is at least 25 and +DI is above −DI |
| 200-bar average + MACD | Long only while both are bullish |

## Experiments

| Script | Question | Method | Needs prices |
|---|---|---|---|
| `v01_simulate.py` | How did the 156 combinations perform? | Simulates trades after costs and writes the canonical summary | Yes |
| `v02_usdjpy_equity.py` | What happened to ¥1,000,000 in USDJPY? | Three daily methods versus simply holding dollars | Yes |
| `v03_markets.py` | Does anything work in all four markets? | Table of final values | No |
| `v04_persistence.py` | Do past winners keep winning? | First half versus second half | No |
| `v05_why_lose.py` | Why do they lose? | Gap to the break-even win rate; cost by timeframe | Partly |
| `v06_luck.py` | Can the results be told apart from luck? | 2,000 coin-flip versions; a test that accounts for many trials | Yes |
| `v07_checks.py` | Is the calculation right? | Independent recalculation, look-ahead test, cost identity | Yes |
| `v08_article_numbers.py` | Are the article's numbers right? | Compares 182 article figures with the canonical CSVs | No |
| `v09_one_combination.py` | Does one representative combination work? | Rule and criteria fixed in advance, run on USDJPY, checked in the other three markets | Yes |
| `v10_why.py` | Why do they lose, and what can be predicted? | Predictive power versus cost, overlap of methods, profit targets, direction versus size | Yes |
| `v11_diagrams.py` | Explanatory diagrams for the article | Reads the canonical CSVs and renders HTML with Chrome; does nothing if Chrome is missing (set `CHROME_PATH` to point to it) | No |

## Key Results

**Capital shrank in 123 of 156 combinations (79%). The median result of ¥1,000,000 was ¥780,000.**

![](results/v03_markets.png)

| 39 combinations each | USDJPY | EURUSD | EURJPY | AUDUSD |
|---|---:|---:|---:|---:|
| Combinations that grew | 15 | 3 | 10 | 5 |
| Median of ¥1,000,000 (¥10,000) | 92 | 74 | 81 | 63 |

- **None of the 39 method-and-timeframe pairs grew in all four markets.**
- None had a significant gain (t > 1.96); 24 had a significant loss.
- With equal money in the four markets, 3 of 39 were positive, at most +0.27% a year.
- **Before spread and swap, the average was +0.01% a year, essentially zero** (76 combinations positive). It falls to −0.78% after swap and −1.41% after spread.

### Do past winners keep winning? (v04)

| Result in 2010–2017 | Count | Also positive in 2018–2026 | Share |
|---|---:|---:|---:|
| Positive | 51 | 15 | 29% |
| Negative | 105 | 32 | 30% |

The ten best combinations of the first half fell from +3.8% to −0.6% a year.

### Why they lose (v05, v06)

| Daily bars, four-market average | Actual win rate | Break-even win rate |
|---|---:|---:|
| Golden cross 50/200 | 29% | 36% |
| MACD | 33% | 35% |
| RSI | 58% | 70% |

| Timeframe | Trades a year | Before spread and swap | After swap | 0.6 pips | 2.1 pips |
|---|---:|---:|---:|---:|---:|
| 1 hour | 253 | +0.2% | −0.6% | −2.1% | −5.7% |
| 4 hours | 64 | 0.0% | −0.8% | −1.2% | −2.1% |
| 1 day | 11 | −0.2% | −0.9% | −1.0% | −1.2% |

Against 2,000 versions whose direction was set by coin flips, the average rank was the 50th percentile, so the results cannot be told apart from luck.

### One representative combination, fixed in advance, on USDJPY (v09)

This asks whether a combination works where single signals do not. The rule and the pass criteria were fixed before any result was computed.

| Item | Rule |
|---|---|
| Direction | Long only when the daily close is above its 200-day average, short only when below |
| Trigger | 4-hour MACD (12/26/9) crosses its signal in that direction |
| Filter | No buying when 4-hour RSI (14) is 70 or more, no selling when it is 30 or less |
| Exit | Stop at 2×ATR (14), target at 4×ATR (reward 2 for risk 1) |

**¥1,000,000 in USDJPY became ¥1,010,000 after about 15 years.** Over 508 trades the win rate was 34.4%, against a break-even rate of 34.3%.

![](results/v09_one_combination.png)

| Same rule | USDJPY | EURUSD | EURJPY | AUDUSD |
|---|---:|---:|---:|---:|
| Trades | 508 | 565 | 555 | 592 |
| Annual return after costs | +0.2% | +0.8% | −0.7% | −3.4% |
| t-value | 0.2 | 0.6 | −0.4 | −2.0 |
| To 2017 / from 2018 | −0.5% / +0.8% | −0.3% / +1.7% | −1.5% / 0.0% | −2.9% / −3.8% |
| Result of ¥1,000,000 (¥10,000) | 101 | 111 | 87 | 57 |

| Criterion fixed in advance | Result |
|---|---|
| Positive mean in USDJPY with t of at least 2 | Fail (t 0.2) |
| Positive in both halves | Fail (first half negative) |
| Top 5% of 2,000 versions with random entry times | Fail (top 29%) |
| Positive in at least two of the other three markets | Fail (one) |

None of 36 alternative settings was positive in all four markets. In USDJPY 16 were positive, at best +1.9% a year (t 1.1).

### Why they lose (v10)

Expected profit per trade is split into "predictive power × size of the move − cost". Predictive power is the mean result before costs divided by the spread of results.

| Timeframe | Size of the move | Spread and swap | Power needed | Actual power |
|---|---:|---:|---:|---:|
| 1 hour | 0.65% | 0.011% | 1.7% | −0.1% |
| 4 hours | 1.27% | 0.029% | 2.3% | +0.1% |
| 1 day | 3.03% | 0.148% | 4.9% | −1.8% |

- **Actual power cannot be told apart from zero** (t before costs of −0.4 to +0.5).
- **Judging by correlated results, the 13 methods are worth only 3 to 4 independent ones.** Adding indicators adds little information.
- **Changing the profit target leaves the win rate close to that of a random walk.** For targets of 0.5 to 4 times the stop, the four-market average is −0.6% to −1.0% a year.
- **Direction is not predictable, but the size of moves partly is.** Between one 20-day period and the next, the correlation is −0.06 to +0.04 for direction and +0.46 to +0.63 for volatility.

![](results/v10_direction_vs_size.png)

## Caveats

1. **The 156 combinations are not 156 independent experiments.** Methods and markets move together.
2. **In AUDUSD alone, first-half and second-half ranks are similar (rank correlation +0.68).** The other three are +0.01 to +0.06, so "past results are useless" would be too strong for every market.
3. **On hourly USDJPY, five trend-type methods rank in the top 2.5% of coin flips.** The best, Bollinger trend, turned 1,000,000 into 1,580,000 yen (t 1.93), but after allowing for 39 trials, luck alone does this 42% of the time.
4. **The comparison with holding dollars (¥1,850,000) reflects a period of yen weakness.**
5. **A small edge of about 1% a year cannot be ruled out.** The 156 combinations do not cover other settings, stop-loss or take-profit rules, or human discretion.
6. **t-values are computed in two ways.** `v01_summary.csv` uses daily returns (Newey-West) and `v06_family_test.csv` uses weekly returns. The Bollinger trend result above is 1.93 daily and 1.98 weekly. "None had t > 1.96" refers to the daily values.
7. **v09 tests only one combination.** MACD methods were already known to do relatively well in USDJPY, so the other three markets carry more weight. The mean per trade was +0.004R (R is the stop distance), with a 95% range of −0.12R to +0.13R. A smaller edge would go undetected.

## Next Steps

1. Test a longer history from the 1970s with public data, such as daily rates published by central banks.
2. Add market-regime filters.
3. Study non-standard settings with separate selection and verification periods.
