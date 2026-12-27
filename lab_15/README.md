# lab_15: How to Use Volatility — 98 Years of US Stocks and Other Markets

日本語: [README.ja.md](README.ja.md)

This lab supports a Japanese Qiita article in preparation, "ボラティリティをどう使うのか ―― なぜMaxDDを下げる必要があるのか" (How to use volatility, and why drawdowns need to be smaller). The manuscript is in [article/article_usage_qiita.ja.md](article/article_usage_qiita.ja.md).

Volatility, the size of price moves, carries over from one period to the next, so it can be forecast. The lab has two parts.

1. **Does the forecast add profit?** (v01 to v10) Tested on 98 years of US stock returns and seven other series. The first outline, "Why doesn't predictable volatility lead directly to profit?", is kept in [article/article_outline.ja.md](article/article_outline.ja.md).
2. **What is the forecast good for?** (v11 to v17) Forecasting methods, stop width and position size, allocation across markets, and a comparison with option prices. Hypotheses and thresholds are in [DESIGN_usage.ja.md](DESIGN_usage.ja.md) (Japanese).

This is an educational experiment. It is not investment advice and not a trading signal.

## Layout

| Type | Path |
|---|---|
| Article manuscript | `article/article_usage_qiita.ja.md` |
| First outline | `article/article_outline.ja.md` |
| Design of the usage experiments | `DESIGN_usage.ja.md` (hypotheses, settings, thresholds, and a record of changes made after seeing results; Japanese) |
| Shared settings | `common.py` (periods, position rule, cost, random seed, plot style) |
| Data loader | `data.py` |
| Calculations | `engine.py` (forecast, positions, P&L, risk), `experiments.py` (experiments 1 to 3) |
| Scripts | `v01_data_audit.py` through `v17_usage_numbers.py` |
| Batch runner | `run_all.py` |
| Input data location | `data/` (price files not included, see [data/README.md](data/README.md)) |
| Outputs (figures, CSV, logs) | `results/` |

## Data Dependencies

The main analysis uses daily returns of the whole US stock market from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). They include dividends and are in excess of the short-term interest rate (1928 to 2025, 25,700 days). The other series are the S&P 500, NASDAQ-100 (QQQ), DAX, USDJPY, EURUSD, AUDJPY, and Bitcoin. The usage experiments also use the VIX and hourly bars for USDJPY, EURUSD, EURJPY, and AUDUSD.

**The price files are not in this repository, because redistribution rights have not been confirmed.** See [data/README.md](data/README.md) for sources and formats, and `results/v01_sha256.csv` for the SHA-256 of the files used.

## Reproduce

From the repository root:

```bash
python3 -m pip install -r lab_15/requirements.txt
python3 lab_15/run_all.py
```

The full run takes about 45 seconds. Without the price files, the runner executes only the code checks on synthetic markets (v02) and the number checks (v10, v17). With only the French Data Library file, it also draws the outline figures (v09). Japanese chart labels use Hiragino Sans (macOS) or Noto Sans CJK JP (Linux).

## Fixed Settings

These apply to v01 through v10. The settings for v11 through v14 are in [DESIGN_usage.ja.md](DESIGN_usage.ja.md).

| Item | Rule |
|---|---|
| Volatility | Root mean square of daily returns, mean not subtracted. Annualized with the actual number of trading days in the past year |
| Period | 21 trading days. The range over all 21 possible start days is also reported |
| Forecast | Regression of the next 21 days on 5-, 21-, and 63-day log volatility, re-estimated every 21 days using only samples whose 21-day outcome is already known |
| Predicted part / surprise | Log volatility forecast before the period / actual minus forecast |
| Position | 15% ÷ forecast volatility, capped at 100%. Computed daily, changed only when it is off by more than 10 points |
| Fill and cost | Computed at the close of day t, traded at the close of day t+1, 0.05% one way |
| Benchmark | Constant holding, scaled to the same full-period volatility |
| Range of chance | The middle 95% of correlations over 2,000 versions with the signs of daily returns flipped at random |
| 95% interval | 5,000 resamples of 21-day blocks, recomputing the benchmark scale each time |

The usual formula for testing a correlation is not used, because turbulent periods carry too much weight. Even with randomly flipped signs, it called 22% to 27% of the US stock samples significant, where 5% is expected.

## Verification Design

| Script | Question | Method | Price files |
|---|---|---|---|
| `v01_data_audit.py` | Is the data sound? | Periods, gaps, Saturday trading, agreement with other series, SHA-256 | Needed |
| `v02_code_checks.py` | Is the code correct? | 12 conditions on synthetic markets with known answers, including a look-ahead test | Not needed |
| `v03_persistence.py` | Experiment 1: what carries over to the next period? | Correlation between neighboring 21-day periods | Needed |
| `v04_decompose.py` | Experiment 2: are losses tied to the predicted part or to the surprise? | Correlation of each part with the return of the same period | Needed |
| `v05_sizing.py` | Experiment 3: what happens to profit and risk when positions follow the forecast? | Comparison with constant holding at equal volatility; every alternative setting is reported | Needed |
| `v06_var.py` | Experiment 4: do unexpected losses still come in clusters? | Next-day 99% VaR, 1,000-day standard deviation against a recency-weighted version | Needed |
| `v07_markets.py` | Does it hold elsewhere? | Experiments 1 to 3 on eight series | Needed |
| `v08_recalc.py` | Are the main numbers right? | Five values recomputed in a different way, without `engine.py` | Needed |
| `v09_article_figures.py` | Outline figures | The three figures for the first outline (from 1928 and 1931) | Partly needed |
| `v10_article_numbers.py` | Are the numbers in the outline and READMEs right? | Checked against the canonical CSVs | Not needed |
| `v11_forecast_methods.py` | Does a forecast need a sophisticated method? | Errors of recent volatility, a recency-weighted average, and the regression on eight series | Needed |
| `v12_stop_width.py` | What changes when the stop width follows volatility? | Hourly bars in four FX markets, opening both a long and a short every day | Needed |
| `v13_equal_risk.py` | Where does the risk sit in an equal-money portfolio? | Share of total variance from QQQ, USDJPY, and Bitcoin | Needed |
| `v14_options.py` | Is the forecast already in option prices? | S&P 500 volatility compared with the VIX | Needed |
| `v15_usage_recalc.py` | Are the v11 to v14 numbers right? | 16 values recomputed in a different way | Needed |
| `v16_usage_figures.py` | Figures on the uses | Ten figures for the article (including the header image), three for the README only (stop width, allocation, options), the rolling one-year figure, plus the multipliers for loss estimates | Needed |
| `v17_usage_numbers.py` | Are the numbers in the article and READMEs right? | Checked against the canonical CSVs; the numbers behind the 1990 figures are recomputed in a different way | Partly needed |

## Current Results 1: Does the Forecast Add Profit? (v01 to v10)

**Forecasting volatility did not clearly add profit. What it clearly did was even out the amount of risk taken.** The table shows the whole US stock market.

| Experiment | Result | Verdict |
|---|---|---|
| 1. Persistence | Correlation with the next 21 days: returns −0.01, volatility +0.71 | Supported |
| 2. Decomposition | Correlation with returns: surprise −0.39 (range of chance −0.10 to +0.10), predicted part +0.06 (−0.09 to +0.09) | Supported for the surprise; nothing detected for the predicted part |
| 3a. Profit | +0.82% a year against constant holding (95% interval −0.01% to +1.66%) | Cannot be called a win |
| 3b. Amount of risk | Highest ÷ lowest one-year volatility falls from 10.1 to 5.0, a 51% cut | Met (threshold: a cut of at least 30%) |
| 4. Loss estimates | Most breaches of 99% VaR within 21 days falls from 11 to 4 | Clusters shrink but remain |

### Only the size of moves carries over (v03)

![](results/v03_persistence.png)

### Returns are tied to the surprise, not to the forecast (v04, v07)

Average returns were not negative even when turbulence was forecast. They were negative in periods that turned out rougher than forecast.

![](results/v04_decompose.png)

| Market | Period | Exp. 1: volatility correlation | Exp. 2: surprise correlation | Range of chance | Exp. 2 verdict |
|---|---|---:|---:|---:|---|
| US stocks (whole market) | 1928–2025 | +0.71 | −0.39 | −0.10 to +0.10 | Supported |
| S&P 500 | 1969–2023 | +0.69 | −0.38 | −0.16 to +0.16 | Supported |
| NASDAQ-100 (QQQ) | 1999–2026 | +0.75 | −0.42 | −0.16 to +0.16 | Supported |
| DAX | 1988–2023 | +0.68 | −0.35 | −0.14 to +0.14 | Supported |
| USDJPY | 2010–2026 | +0.55 | −0.07 | −0.20 to +0.20 | Cannot tell |
| EURUSD | 2010–2026 | +0.70 | −0.01 | −0.19 to +0.20 | Cannot tell |
| AUDJPY | 2010–2026 | +0.48 | −0.33 | −0.21 to +0.21 | Supported |
| Bitcoin | 2014–2026 | +0.47 | +0.05 | −0.19 to +0.18 | Cannot tell |

![](results/v07_markets.png)

The surprise is known only after the period ends, so it cannot serve as a trading signal.

### Little extra profit, but steadier risk (v05)

![](results/v05_year_vol.png)

| Setting (US stocks) | Difference from constant holding (per year) | 95% interval |
|---|---:|---:|
| **Main: regression forecast, daily decision** | +0.82% | −0.01% to +1.66% |
| Decision every 21 days | +0.40% | −0.47% to +1.29% |
| Past 10-day volatility | +1.07% | +0.09% to +2.02% |
| Past 21-day volatility | +0.93% | −0.04% to +1.89% |
| Past 42-day volatility | +0.73% | −0.26% to +1.70% |
| Past 63-day volatility | +0.81% | −0.15% to +1.78% |
| Past 126-day volatility | +0.54% | −0.40% to +1.49% |
| Cap of 150% | +1.22% | −0.21% to +2.61% |
| Cost 0% | +0.87% | +0.03% to +1.70% |
| Cost 0.10% | +0.78% | −0.05% to +1.61% |
| Cost 0.20% | +0.70% | −0.14% to +1.53% |
| Annualized with √252 | +0.73% | −0.05% to +1.49% |
| Regression forecast, from 1990 | +0.90% | −0.25% to +2.16% |
| VIX as the forecast, from 1990 | +0.40% | −0.84% to +1.71% |
| Reference: future volatility known in advance | +4.81% | +3.69% to +5.96% |

| Amount of risk | Adjusted | Constant |
|---|---:|---:|
| Range of one-year volatility | 4% to 22% | 4% to 37% |
| Average of the worst 1% of days | −3.01% | −3.31% |
| Maximum drawdown | −51% | −57% |

Difference from constant holding in the other markets:

| Market | Difference (per year) | 95% interval |
|---|---:|---:|
| S&P 500 | +0.42% | −0.55% to +1.47% |
| NASDAQ-100 (QQQ) | +2.00% | +0.01% to +3.87% |
| DAX | +0.45% | −0.90% to +1.83% |
| AUDJPY | −0.24% | −0.43% to −0.09% |
| Bitcoin | +1.87% | −1.02% to +4.96% |

USDJPY and EURUSD are left out of experiment 3, because their volatility stays below 15% and the position never leaves 100%.

### Clusters of unexpected losses shrink but do not vanish (v06)

| Days beyond the 99% VaR | Market | Share (1% expected) | Most within 21 days | Chance that the next day is also beyond |
|---|---|---:|---:|---:|
| 1,000-day standard deviation | US stocks (whole market) | 1.04% | 11 | 8.1% |
| Recency-weighted (factor 0.94 a day) | US stocks (whole market) | 0.93% | 4 | 3.2% |
| 1,000-day standard deviation | S&P 500 | 1.19% | 11 | 8.6% |
| Recency-weighted (factor 0.94 a day) | S&P 500 | 1.40% | 6 | 4.9% |

![](results/v06_var.png)

### Code checks (v02, v08)

- All 12 conditions on synthetic markets passed. The difference from constant holding matches the known answer within sampling error.
- On 8,000 synthetic markets with no relationship, the range of chance flagged about 5%, as designed.
- When the code was deliberately shown the next day, the look-ahead test caught it 20 times out of 20.
- Five main values recomputed in a different way all matched.

## Current Results 2: What Is the Forecast Good For? (v11 to v17)

**It was useful for evening out the amount of risk and for spotting concentration. No use that generates profit was found.** In the comparison from 1990, holding less when turbulence was forecast cut MaxDD, the largest fall from a peak, from −55% with 100% stocks to −43%.

| Experiment | Hypothesis set in advance | Result | Verdict |
|---|---|---|---|
| Forecasting method (v11) | The regression beats plain 21-day volatility by less than 0.10 (median of eight series) | The gap is 0.129 | **Not supported** |
| Stop width (v12) | The gap in stop-out rates between calm and turbulent periods falls to half or less | 0.47 times for USDJPY, 0.68 to 0.75 times for the other three | Supported for USDJPY, **not supported for the other three** |
| Allocation (v13) | The largest market's share of risk falls by at least 20 points | From 84% to 38% | Supported |
| Options (v14) | None (a trial calculation had already been seen) | Correlation with the option buyer's approximate P&L: predicted part +0.02, surprise +0.64 | Not judged |

### Position size: comparison from 1990 (v05, v16)

![](results/usage_growth_1990.png)

The article compares the ways of holding stocks over 1990 to 2025, a period closer to its readers. The settings match one of the sensitivity checks fixed in advance in v05. However, **the decision to use this period in the article was made after seeing the results from 1931**.

| Holding | Assets grew by a factor of | MaxDD | Gain needed to recover | Sharpe ratio |
|---|---:|---:|---:|---:|
| Adjusted to the forecast | 33.5 | −43% | +75% | 0.58 |
| Constant holding (77% stocks) | 24.2 | −44% | +80% | 0.51 |
| 100% stocks (for reference) | 40.8 | −55% | +120% | 0.51 |

Assets include short-term interest on cash; taxes and inflation are ignored. The gain over constant holding is +0.9% a year (95% interval −0.2% to +2.2%), which includes zero, as do the results from 1931. The size of asset swings in the most turbulent year, relative to the calmest, shrank from 6.1 times to 3.1 times.

The next table counts days with large moves in total assets, and the years needed to get back to the level before each fall. **Both were added after seeing the results and do not confirm a hypothesis.**

| Holding | Days down more than 3% | Days up more than 3% | Worst day | Years to recover, fall from 2000 | Years to recover, fall from 2007 |
|---|---:|---:|---:|---:|---:|
| Adjusted to the forecast | 39 | 25 | −6.6% | 6.1 | 3.2 |
| Constant holding (77% stocks) | 51 | 46 | −9.3% | 5.9 | 3.4 |
| 100% stocks (for reference) | 104 | 102 | −12.0% | 6.6 | 4.4 |

Days with large losses fell to less than half of those with 100% stocks, but days with large gains fell as well. Investor psychology was not measured.

### Forecasting methods (v11)

How much each method cuts the forecast error compared with the average over all past days: 1 means no error, 0 means no gain.

| Method | US stocks | S&P 500 | QQQ | DAX | USDJPY | EURUSD | AUDJPY | Bitcoin | Median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Past 5 days | +0.44 | −0.01 | +0.59 | +0.05 | −0.15 | −0.08 | −0.52 | −0.26 | −0.05 |
| Past 21 days | +0.70 | +0.40 | +0.75 | +0.46 | +0.31 | +0.50 | +0.35 | +0.19 | +0.43 |
| Past 63 days | +0.70 | +0.41 | +0.74 | +0.48 | +0.34 | +0.56 | +0.37 | +0.35 | +0.45 |
| Past 252 days | +0.64 | +0.22 | +0.66 | +0.30 | +0.14 | +0.41 | +0.28 | +0.28 | +0.29 |
| Recency-weighted (factor 0.94 a day) | +0.73 | +0.48 | +0.77 | +0.53 | +0.44 | +0.57 | +0.39 | +0.32 | +0.51 |
| Regression | +0.75 | +0.53 | +0.79 | +0.58 | +0.45 | +0.59 | +0.49 | +0.42 | +0.56 |

For sizing a US stock position, however, the choice of method makes little difference (`results/v11_sizing_by_method.csv`).

### Stop width and position size (v12)

![](results/usage_fig2_stop.png)

Results at the settings fixed in advance (2010 to 2026). Each cell is the share of trades stopped out, calm period → turbulent period.

| Market | Same width every day | Width follows the past 21 days | Ratio of the gaps |
|---|---:|---:|---:|
| USDJPY | 16% → 40% | 38% → 26% | 0.47 |
| EURUSD | 15% → 31% | 38% → 27% | 0.68 |
| EURJPY | 14% → 30% | 39% → 27% | 0.75 |
| AUDUSD | 19% → 34% | 38% → 27% | 0.73 |

Following the past 21 days reversed the gap, so other forecasts were compared as well. **This analysis was added after seeing the first results and does not confirm a hypothesis.** The numbers are turbulent minus calm, in points, on the same days from 2013 to 2026.

| Width based on | USDJPY | EURUSD | EURJPY | AUDUSD |
|---|---:|---:|---:|---:|
| Same width every day | +28 | +18 | +16 | +16 |
| Past 21 days | −10 | −12 | −13 | −13 |
| Recency-weighted (factor 0.94 a day) | −7 | −9 | −9 | −10 |
| Regression | +7 | −3 | +0 | −2 |

The average P&L per trade was close to zero for every width.

### Allocation across markets (v13)

![](results/usage_fig3_share.png)

| Market | Equal money: share of risk | Scaled by volatility: share of risk | Scaled by volatility: average weight |
|---|---:|---:|---:|
| NASDAQ-100 (QQQ) | 14% | 35% | 29% |
| USDJPY | 2% | 27% | 62% |
| Bitcoin | 84% | 38% | 10% |

MaxDD fell from −41% to −15% (added after seeing the results; −14% to −16% with the other three-market settings). The average return also fell, from +33.8% to +14.7% a year. Divided by volatility, both come to about 1.3.

### Comparison with option prices (v14)

![](results/usage_fig4_options.png)

Share of the next 21 days' volatility explained: own forecast 51%, VIX 59%, both 59%. What past prices can tell was almost entirely in the VIX already.

### Checks (v15, v17)

- The 16 main values from v11 to v14, recomputed in a different way, all matched.
- For the results from 1990, 61 values (asset growth, MaxDD, days with large moves, years to recover, Sharpe ratios, correlations and others) were recomputed day by day without `engine.py`, and all matched.

## Caveats

1. **The difference from constant holding only just includes zero.** With 10-day volatility, or with zero cost, the lower end is slightly above zero, and the same holds for the NASDAQ-100. Picking only the good settings would not justify a claim of beating the benchmark. On synthetic markets this 95% interval contained the true value 93% of the time, so it is slightly too narrow.
2. **This does not prove that there is no extra profit.** The data can detect, with 80% probability, a difference of 1.2% a year or more. A smaller edge could exist without being confirmed.
3. **It does not show that surprises cause losses.** On a synthetic market with constant expected returns, the tendency of volatility to rise when prices fall is enough to produce a surprise correlation of −0.29.
4. **Steadier risk follows almost automatically from persistent volatility.** About 98% of synthetic markets with persistence met the threshold, and 0% without it. It is not counted as a separate finding.
5. **The maximum drawdown barely changes against constant holding at the same volatility.** Against 100% stocks it shrinks, but by how much depends on how the fall unfolds. In the 1987 crash, which came without warning, volatility rose as much with adjustment as without it.
6. **The four stock series move with the same events.** They are not four independent pieces of evidence.
7. **For the S&P 500, even the recency-weighted VaR was breached on 1.40% of days, which does not fit the expected 1%.**
8. **The US results are not a test on untouched data.** The settings and the 30% threshold were chosen after preliminary calculations on US stocks.
9. **Some things are simplified.** Position weights are treated as constant between trades, no cost is charged to constant holding, FX returns exclude interest differentials, and QQQ excludes dividends.
10. **The gain from volatility-based stops is not settled.** The method fixed in advance missed its threshold in three of four markets. The regression-based width still needs a test on other data.
11. **The returns in the allocation test are not a guide.** Bitcoin was chosen with hindsight, after a large rise, and no costs are charged.
12. **The option P&L is approximate.** It assumes trading at the level of the VIX, without costs, which is not a price anyone can trade.

## Next Steps

1. Check the main results on a long S&P 500 series starting in 1928.
2. Check them on a long stock index from outside the US whose publication terms can be confirmed.
3. Add interest differentials to the FX series.
4. Test the regression-based stop width on a market or period not used here.
