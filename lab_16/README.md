# lab_16: Put Insurance Simulator — What One Put Costs and How Much It Protects

日本語: [README.ja.md](README.ja.md)

An educational lab on what it costs to protect an S&P 500 stock position with a single put option, and where the loss stops. It contains a tool that runs in the browser, plus the code and results of experiments on past markets. It supports the first part of a Japanese article series in preparation, "プットオプションを株の保険として使う" (Using put options as insurance for stocks). The manuscript is in [article/put_insurance_part1_qiita.md](article/put_insurance_part1_qiita.md).

This is not a trading strategy or investment advice. Prices come from a model based on the VIX. They are not market quotes.

## Two Ways to Experiment

| | Simulator | Experiments on past markets |
|---|---|---|
| Question | What does one put cost today, and how much does it protect? | What if you had bought at each of 430 month-ends since 1990? |
| You need | A browser | Python 3.9 or later (matplotlib only for the figures) |
| Start here | "Open the Simulator" below | "[Experiment on Past Markets](#experiment-on-past-markets)" below |

## Open the Simulator

**[Open the simulator](https://tikeda123.github.io/article_lab/lab_16/put_price_tool.html)**

It runs in the browser. Nothing needs to be installed and no market data is required. To keep a copy, save [put_price_tool.html](put_price_tool.html) and open it in a browser. Your inputs never leave the page. Only the fonts are loaded from Google Fonts, and the tool also works offline. The screen is in Japanese; the tables below translate the labels.

## Files

| File | Content |
|---|---|
| `put_price_tool.html` | The tool: HTML, CSS, and JavaScript in one file |
| `card.png` | The image shown when a link to the tool is posted on X and similar services |
| `check_prices.py` | Checks the prices against a separately written calculation |
| `get_data.py` | Downloads the market data from the official sources |
| `experiment.py` | Tests your own conditions on past markets |
| `run_all.py` | Runs every experiment in the article |
| `model.py` | The pricing model and the calculation for one purchase |
| `v01_data_check.py` to `v05_article_numbers.py` | Data check, tables, past-market experiments, figures, and a check of the article's numbers |
| `results/` | Results: CSV files, figures, and script output |
| `article/put_insurance_part1_qiita.md` | Manuscript of the first article in Japanese (before posting to Qiita) |
| `article/images/` | Figures 1 to 9 of the manuscript |
| `data/README.md` | Where the data come from and how they are built |
| `README.md` / `README.ja.md` | Documentation (English / Japanese) |

## How to Use the Simulator

### Right side: inputs

| Label | What it sets | In insurance terms |
|---|---|---|
| 守る株の額 | Value of the stocks to protect, in dollars | Insured amount |
| 行使価格 | Strike, as % below the current price (1 to 40%) | Deductible |
| 期間 | Days to expiry (14 to 365) | Policy period |
| 今のVIX | VIX on the purchase date (9 to 80) | Market rate for insurance |
| 買ってから何日後を見るか | Day on which to view profit and loss; does not change the premium | None |

細かい設定 (advanced settings) changes the S&P 500 level, interest rate, dividend yield, and how far the VIX rises when stocks fall. It can also add a sold put or a sold call. 初期設定に戻す resets everything.

### Left side: results

Example: $10,000, strike 20% below, 180 days, VIX 35.

| On screen | Meaning |
|---|---|
| 188ドル (1.88%) | Premium, paid up front |
| 3.8% | Cost of buying at the same price for a year: 1.88% × 365 ÷ 180 |
| 21.9% | Loss if the index is 30% lower at expiry: 20% deductible + 1.9% premium |
| +1.9% | Rise needed to break even at expiry |
| Three lines in the chart | Stocks only (株だけ), at expiry (満期), and on the chosen day. Hover to read the values |

Below the chart are a table by price and day, the Greeks, and a comparison with an actual quote.

### Change one input at a time

Starting from the defaults ($10,000, 20% below, 180 days, VIX 22):

| Change | Premium | Maximum loss at expiry | Stocks down 20% after 60 days |
|---|---:|---:|---:|
| None | $84 (0.84%) | 20.8% | −13.6% |
| VIX to 35 | $188 (1.88%) | 21.9% | −13.0% |
| Strike to 10% below | $215 (2.15%) | 12.2% | −9.4% |
| Period to 365 days | $178 (1.78%) | 21.8% | −12.9% |

## Experiment on Past Markets

### 1. Prepare

Clone the repository and run the commands inside it.

```bash
git clone https://github.com/tikeda123/article_lab.git
cd article_lab
python3 lab_16/get_data.py
```

`get_data.py` downloads S&P 500, VIX, interest rate, and dividend data from the official sources (about 1.5 MB). These data may not be redistributed, so they are not in the repository. See [data/README.md](data/README.md) for the sources.

### 2. Try your own conditions

```bash
python3 lab_16/experiment.py --down 5 10 15 20
```

The script buys once at every month-end, holds to expiry, and prints a summary (in Japanese). This example gives:

| Strike | Average premium | Worst year, stocks only | Worst year, with put | Average result (stocks only → with put) | Put paid out |
|---|---:|---:|---:|---:|---:|
| 5% below | 5.70% | −43.3% | −10.5% | +12.4% → +8.1% | 14.4% |
| 10% below | 4.15% | −43.3% | −13.8% | +12.4% → +9.1% | 10.7% |
| 15% below (as in the article) | 2.97% | −43.3% | −17.4% | +12.4% → +9.9% | 7.7% |
| 20% below | 2.09% | −43.3% | −21.2% | +12.4% → +10.5% | 5.1% |

The worst year is a different period for stocks only and for stocks with the put. For a comparison of the same year, see experiment 4 under "Results" below.

You can change five conditions. If you list several values, every combination is calculated.

| Option | Meaning | Example |
|---|---|---|
| `--down` | Strike, as % below the index level | `--down 10 15` |
| `--months` | Months to expiry | `--months 1 3 6 12` |
| `--vol-up` | Volatility points added to the model, to test puts that cost more than the model says | `--vol-up 0 2 4` |
| `--fee` | Purchase cost, as % of the premium | `--fee 2 10` |
| `--start`, `--end` | Range of purchase years | `--start 2000 --end 2012` |

Each purchase is saved in `lab_16/my_results/experiment.csv`, which opens in a spreadsheet.

### 3. Reproduce every experiment in the article

```bash
python3 -m pip install -r lab_16/requirements.txt
python3 lab_16/run_all.py
```

This rebuilds `results/` and checks it against the numbers in the article. If everything matches, all five lines show `OK` with 0 NG. Without the data, it only checks the saved results against the article.

## Results

The conditions are a strike 15% below and one year to expiry. Experiments 1 to 3 use values from November 30, 2026. Experiments 4 and 5 use past data.

| Experiment | Result | File |
|---|---|---|
| 1. Is a shorter period cheaper? | 30 days 0.10%, 90 days 0.57%, 180 days 1.28%, one year 2.45%. The 30-day put only covers a fall of more than 15% within 30 days | `exp1_by_period.csv` |
| 2. What if you buy after fear has risen? | The one-year premium is 2.0% at VIX 15 and 10.2% at VIX 80 | `exp2_by_vix.csv`, `fig4_vix.png` |
| 3. What if stocks crash before expiry? | If stocks are down 20% after three months with the VIX at 45, the combined loss is 12.4% | `exp3_before_expiry.csv` |
| 4. Did it protect at every past starting point? | The average result fell from +12.4% to +9.9%. The put paid out in 33 of 430 cases and beat stocks only in 27. In the worst year for stocks only (from the end of February 2008), −43.3% became −16.6%. The worst year with the put (from the end of October 2001) was −17.4%, worse than −15.1% for stocks only | `exp4_history.csv`, `exp4_summary.csv`, `fig5_history.png` |
| 5. How did 2008 and 2020 differ? | At the end of 2008, −37.0% became −16.0%. In March 2020, −30.4% became −12.4%, but by year-end the put was worth nothing | `exp5_2008_2020.csv`, `fig6_2008_2020.png` |

![One-year results of 430 purchases: even in years of large falls, the loss with a put stops at about 17%](results/fig5_history.png)

![Stocks only and stocks with a put in 2008 and 2020](results/fig6_2008_2020.png)

The figures and numbers in the article are in these files.

| Article | File |
|---|---|
| Figure 3: result at expiry for stocks plus a put | `fig1_payoff.png`, `payoff_at_expiry.csv` |
| Figure 5: maximum loss at other strikes | `fig2_strikes.png`, `by_strike.csv` |
| Figure 6: calculating the premium, including by hand | `worked_example.csv` |
| Figure 8: one-year results of the 430 cases | `fig5_history.png` |
| Figure 9: 2008 and 2020 | `fig6_2008_2020.png` |

Figures 1 to 6 in the article are slides. They look different from the figures in `results/`, but the numbers are the same. Figures 1, 2, and 4 (key points, matching insurance terms, and the maximum loss formula) and Figure 7 (a screenshot of the simulator) are not in `results/`. All figures of the manuscript are in `article/images/`. `fig4_vix.png` is an extra figure that is not in the article.

### Assumptions in experiments 4 and 5

- The starting capital is the stocks plus the put premium. Dividends are reinvested in stocks.
- Buying a put costs an extra 2% of the premium plus 0.002% of the index level. Stock commissions, taxes, and currency effects are not included.
- Contract size is ignored: the put covers exactly the full stock position.
- The 430 cases start one month apart, so their periods overlap. They are not 430 independent cases.
- All put prices come from the model. They are not the actual prices of the time. Before December 2007, VIX3M is also estimated from the VIX.
- The estimation formula and the skew were set using data from later periods as well.

## Pricing Method

1. Estimate VIX3M (about three months) from the VIX (30 days): `4.8324 + 0.842999 × VIX`. The past-market experiments use the actual VIX3M from December 2007.
2. Interpolate between 30 and 93 days. Beyond 93 days, move toward an assumed long-run level of 23%.
3. Raise the volatility as the strike moves away from the index level. The size of this skew was set to match the performance of Cboe indexes that keep buying 30-day and 90-day puts (such as PPUT and PPUT3M).
4. Put that volatility into the Black-Scholes formula. Time to expiry is days ÷ 365.

In the simulator, profit and loss before expiry assume that the VIX rises 1.5 points for each 1% fall in stocks. When stocks rise, it falls at 0.3 times that rate.

## Check

Run from the repository root. It needs only the Python standard library and Node.js.

```bash
python3 lab_16/check_prices.py
```

The script compares the tool's prices with a separately written Python calculation in 2,176 cases and verifies the numbers in the simulator table. `v05_article_numbers.py` also compares the prices in `model.py`, used for the experiments, with the same calculation in 900 cases.

## Limits

- The simulator's prices differ from market prices. Against SPX quotes (bid-ask midpoints) on December 31, 2026, its one-year puts came out about 2% too low at 10% below the index, 9% too low at 15% below, and 17% too low at 20% below. A six-month put 20% below was about 29% too low. The error changes from day to day, and prices tend to come out too high when the VIX is low. The [article manuscript](article/put_insurance_part1_qiita.md) (Japanese) has the details. The quotes cannot be redistributed, so the code and data for this comparison are not included. Bid-ask spreads also widen sharply in a crash.
- One XSP contract (the small S&P 500 option) covers about $73,450 of stocks. You cannot buy protection for only $10,000, so read the percentages rather than the dollar amounts.
- The default S&P 500 level, interest rate, and dividend yield are from around November 30, 2026. They do not update.
- Only a single purchase is covered, not buying again after expiry.
- The simulator does not include commissions, taxes, currency effects, or dividends and interest along the way.
- Past results do not promise future performance.

## Data

Historical S&P 500 and VIX data may not be redistributed without the owners' consent, so they are not included. Instead, `get_data.py` downloads them from the official sources. `results/` contains only results calculated in this lab. The simulator does not use market data.

## Feedback

Corrections to the formulas, the screen, or the text are welcome, as are differences you find against actual quotes.
