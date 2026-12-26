# lab_15: Volatility Is Predictable, So Why Doesn't It Turn into Profit? — 98 Years of US Stocks and 7 Other Series

日本語: [README.ja.md](README.ja.md)

This lab supports a Japanese Qiita article in preparation, "なぜ、ボラティリティは予測できるのに、利益に直結しないのか？" (Why doesn't predictable volatility lead directly to profit?). The outline is in [article/article_outline.ja.md](article/article_outline.ja.md).

Volatility, the size of price moves, carries over from one period to the next, so it can be forecast. Using 98 years of US stock returns and seven other series, the lab asks whether that forecast adds profit and, if not, what it is good for.

This is an educational experiment. It is not investment advice and not a trading signal.

## Layout

| Type | Path |
|---|---|
| Article outline | `article/article_outline.ja.md` |
| Shared settings | `common.py` (periods, position rule, cost, random seed, plot style) |
| Data loader | `data.py` |
| Calculations | `engine.py` (forecast, positions, P&L, risk), `experiments.py` (experiments 1 to 3) |
| Scripts | `v01_data_audit.py` through `v10_article_numbers.py` |
| Batch runner | `run_all.py` |
| Input data location | `data/` (price files not included, see [data/README.md](data/README.md)) |
| Outputs (figures, CSV, logs) | `results/` |

## Data Dependencies

The main analysis uses daily returns of the whole US stock market from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). They include dividends and are in excess of the short-term interest rate (1928 to 2025, 25,700 days). The other series are the S&P 500, NASDAQ-100 (QQQ), DAX, USDJPY, EURUSD, AUDJPY, and Bitcoin.

**The price files are not in this repository, because redistribution rights have not been confirmed.** See [data/README.md](data/README.md) for sources and formats, and `results/v01_sha256.csv` for the SHA-256 of the files used.

## Reproduce

From the repository root:

```bash
python3 -m pip install -r lab_15/requirements.txt
python3 lab_15/run_all.py
```

The full run takes about 35 seconds. Without the price files, the runner executes only the code checks on synthetic markets (v02) and the number check (v10). With only the French Data Library file, it also draws the article figures (v09). Japanese chart labels use Hiragino Sans (macOS) or Noto Sans CJK JP (Linux).

## Fixed Settings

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
| `v09_article_figures.py` | Article figures | The three figures for the main text | Partly needed |
| `v10_article_numbers.py` | Are the numbers in the outline and READMEs right? | Checked against the canonical CSVs | Not needed |

## Current Results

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

## Caveats

1. **The difference from constant holding only just includes zero.** With 10-day volatility, or with zero cost, the lower end is slightly above zero, and the same holds for the NASDAQ-100. Picking only the good settings would not justify a claim of beating the benchmark. On synthetic markets this 95% interval contained the true value 93% of the time, so it is slightly too narrow.
2. **This does not prove that there is no extra profit.** The data can detect, with 80% probability, a difference of 1.2% a year or more. A smaller edge could exist without being confirmed.
3. **It does not show that surprises cause losses.** On a synthetic market with constant expected returns, the tendency of volatility to rise when prices fall is enough to produce a surprise correlation of −0.29.
4. **Steadier risk follows almost automatically from persistent volatility.** About 98% of synthetic markets with persistence met the threshold, and 0% without it. It is not counted as a separate finding.
5. **The maximum drawdown barely changes.** In the 1987 crash, which came without warning, volatility rose as much with adjustment as without it.
6. **The four stock series move with the same events.** They are not four independent pieces of evidence.
7. **For the S&P 500, even the recency-weighted VaR was breached on 1.40% of days, which does not fit the expected 1%.**
8. **The US results are not a test on untouched data.** The settings and the 30% threshold were chosen after preliminary calculations on US stocks.
9. **Some things are simplified.** Position weights are treated as constant between trades, no cost is charged to constant holding, FX returns exclude interest differentials, and QQQ excludes dividends.

## Next Steps

1. Check the main results on a long S&P 500 series starting in 1928.
2. Check them on a long stock index from outside the US whose publication terms can be confirmed.
3. Add interest differentials to the FX series.
