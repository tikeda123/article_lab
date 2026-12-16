# lab_13: Trend vs. Drift — Verifying the Mathematical Limits of Drift Extraction

日本語: [README.ja.md](README.ja.md)

This lab supports the Japanese Qiita article "なぜ、これほど明確なトレンドを予測できないのか？ ―― 金融市場におけるドリフト抽出の数学的限界" (link to be added after publication).

The article argues that a visible chart trend is mostly noise, that the predictive drift behind it is tiny relative to daily noise, and that there is a hard upper bound on how much of a time-varying drift can be recovered from past returns. This lab breaks those claims into checkable items and verifies each one with closed-form calculations and Monte Carlo simulations. The code was rebuilt independently from the article text, separately from the generator code the article itself refers to. The lab also adds intuition-building experiments for readers.

This is an educational quant-article experiment. It is not investment advice, not a live trading signal, and not a production estimation system.

## Layout

| Type | Path |
|---|---|
| Article source | `article/drift_article_qiita.md` (article figures in `article/results/`) |
| Shared settings | `common.py` (μ=8%, σ=18%, 252 trading days, 98,280 one-minute bars per year, plot style) |
| Drifting-market model | `kalman_model.py` (OU drift, Kalman filter, EMA, steady-state solution, λ formula) |
| Verification and experiment scripts | `v01_analytic.py` through `v12_regime.py` |
| Batch runner | `run_all.py` |
| Outputs (figures, CSV, logs) | `results/` |

## Data Dependencies

No external market data is required. Every script generates synthetic markets internally with fixed random seeds.

## Reproduce

From the repository root:

```bash
python3 -m pip install -r lab_13/requirements.txt
python3 lab_13/run_all.py
```

The full run takes about 40 seconds (measured on a 10-core Apple Silicon machine). Each script can also run on its own (for example `python3 lab_13/v07_kalman.py`). Scripts write figures and CSVs to `lab_13/results/` and their standard output to `lab_13/results/log_<script>.txt`. Lines that compare against article values are tagged `[OK ]` or `[NG ]`.

Japanese chart labels use Hiragino Sans (macOS) or Noto Sans CJK JP (Linux). If neither font is installed, change `font.family` in `common.py` to another Japanese-capable font.

## Experiments

| Script | Article claim checked | Method |
|---|---|---|
| `v01_analytic.py` | Up-probability table, drift/noise ratios, variance shares, misjudgment theory, T=(2σ/μ)², Kalman gain, EMA RMSE, strategy arithmetic | Closed-form calculations; 45 items compared against the article |
| `v02_article_snippet.py` | Misjudgment counts (33,018 / 15,954 / 8,077 / 2,327 / 733) | Runs the article's own snippet, then repeats the experiment with 200 other seeds |
| `v03_quiz.py` | About 1 in 10 zero-mean paths falls ≥20% in 42 days; the next day is still 50/50 | 2,000,000 paths; conditional counts; naive trend-line t-tests on zero-drift paths |
| `v04_horizon.py` | Even with the true drift known, the next-day up probability is about 51% | 400 years of 1-minute bars aggregated to hour, day, month, and year; additive model and exact GBM |
| `v05_estimation.py` | One year of data gets the direction wrong about 1 time in 3; about 20 years to reach t=2 | Estimate distributions; misjudgment rate and statistical power by horizon |
| `v06_frequency.py` | Minute bars carry no more drift information | Re-aggregation across 500 paths; contrast with σ estimation and OLS trend lines |
| `v07_kalman.py` | Kalman gain ≈0.11%; RMSE 9.95 / 26.13 / 9.63pt; MSE reduction ≈6.4% | 1,000 paths × 10 years, repeated 40 times; steady-state Kalman as a shrunk EMA; signal and Sharpe comparison |
| `v08_beat_kalman.py` | No method, including machine learning, beats Kalman in MSE | EMA/SMA grids with shrinkage, ridge, gradient boosting, MLP (trained on oracle labels), misspecified Kalman |
| `v09_bound_map.py` | The bound changes with drift persistence and noise | Closed-form bound R² as a function of λ=2s²τ/σ²; Riccati and Monte Carlo checks |
| `v10_diversification.py` | Low-correlation diversification thins noise "by number instead of time" | One-factor model with N strategies and correlation ρ |
| `v11_lineup.py` | (Intuition) Can you spot the drifting chart? | Pick the one drifting path out of 8 by eye or by highest return |
| `v12_regime.py` | (Intuition) Optimality depends on assumptions | Two-state ±10% drift; Kalman versus an exact HMM filter |

## Main Outputs

| File | Description |
|---|---|
| `results/v01_analytic_checks.csv` | Article value versus recomputed value for 45 closed-form items |
| `results/v01_up_probability.csv` | Up probability by horizon, additive model versus exact GBM |
| `results/v03_quiz.png`, `results/v03_spurious_trend.png` | Paths after a 20% drop; spurious significance of trend lines |
| `results/v04_horizon.png` | Oracle hit rate and noise/drift ratio by horizon |
| `results/v05_estimation.png` | Drift-estimate distributions, misjudgment rate, and power |
| `results/v06_frequency.png` | μ error stays flat while σ error shrinks with finer bars |
| `results/v07_kalman_paths.png`, `results/v07_kalman_stats.png` | Article-style figure, Kalman ≈ shrunk EMA, sampling distribution of the MSE reduction |
| `results/v08_beat_kalman.png` | Challengers versus Kalman |
| `results/v09_bound_map.png` | Map of the information bound over drift size and persistence |
| `results/v10_diversification.png` | Misjudgment rate and years to t=2 versus N and ρ |
| `results/v11_lineup.png`, `results/v12_regime.png` | Lineup test; regime-switching drift |
| `results/log_*.txt` | Standard output of each script |

## Key Results

- **All article numbers reproduce within sampling error.** 44 of 45 closed-form items match. The one remaining item compares the article's sample value with the population value (see notes). Running the article's own snippet reproduces 33,018 / 15,954 / 8,077 / 2,327 / 733 exactly.
- 9.78% of zero-mean paths (daily σ=2.5%) fall at least 20% in 42 days, matching 9,779 per 100,000. Among them, 50.13% fall the next day (n=195,577). Conditioning on new lows or five down days in a row also leaves the next day at about 50%.
- Fitting a naive OLS trend line to zero-drift paths gives |t|>2 in 80% of 42-day paths and 92% of 252-day paths.
- The Kalman gain on day 369 is 0.1142% (1/876). In the article-style run, RMSE is 9.99 for zero, 26.15 for the 126-day EMA, and 9.66pt for Kalman. Over 40 repeats, the MSE reduction averages 6.77% (95% range 6.33–7.32%); the article's 6.44% lies inside this range.
- None of the 12 challengers beats Kalman, including gradient boosting and an MLP trained on the true (unobservable) drift.
- The extractable share of drift variance depends only on λ = 2s²τ/σ²: R² = 1 − (2/λ)(√(1+λ) − 1) ≈ λ/4. The article's market has λ=0.31, so R²≈6.7%. Reaching R²=50% would require the drift to persist for about 13 years.
- A strategy sized by the optimal Kalman estimate has a theoretical annual Sharpe of about 0.145, which would take about 190 years to confirm at t=2.

## Interpretation Notes

- The article's up-probability table uses an additive normal model. Under exact GBM (log drift μ−σ²/2), the 1-year up probability is 63.85% instead of 67.16%; the daily value is 50.89% instead of 51.12%. The "about 51%" conclusion is unchanged.
- The 6.44% MSE reduction is a sample estimate. The population bound from the steady-state Riccati solution is 6.77%.
- At T=(2σ/μ)²≈20 years, the expected t-statistic equals 2, but the probability of actually observing t>2 (power) is only about 50%. 80% power needs about 41 years.
- Most of the 126-day EMA's MSE comes from not shrinking. Steady-state Kalman equals an EMA with span≈220 days multiplied by 0.126. The correlations with the true drift are nearly identical (0.246 versus 0.254), and so are linear-sizing Sharpe ratios (0.137 for both).
- Identical drift estimates across bar sizes are an algebraic identity: the sum of returns does not depend on aggregation. The statistical reason is that the endpoint difference is sufficient for μ, and the Cramér–Rao bound σ²/T does not depend on bar size.
- All experiments use synthetic, stationary, Gaussian-noise markets. They isolate mechanisms; they are not calibrated forecasts of real markets.
