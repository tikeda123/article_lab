# article_lab: Quant Article Experiment Labs

Japanese: [README.ja.md](README.ja.md)

This repository stores reproducible experiment packages for quant and FX analysis articles. Each article or experiment is organized as a `lab_xxx` directory containing the source data, analysis code, generated figures, summary tables, and documentation needed to reproduce or inspect the article evidence.

The root README is an index. Detailed experiment goals, input data, reproduction commands, key outputs, results, and caveats are documented in each lab's own README.

## Learning Log and Feedback

These article labs also serve as a public learning log for ongoing quant and FX research. The code, data summaries, figures, and article notes are shared so that the assumptions and results can be inspected rather than treated as fixed conclusions.

Corrections, reproducibility checks, alternative interpretations, and new perspectives based on the published data or articles are welcome. When pointing out an issue, please refer to the relevant lab, script, output file, or article section where possible.

## Documentation Languages

The English documentation is the default entry point for GitHub and international readers.

| File | Role |
|---|---|
| `README.md` | English entry point |
| `README.ja.md` | Japanese documentation |
| `lab_xxx/README.md` | English lab documentation |
| `lab_xxx/README.ja.md` | Japanese lab documentation |

When updating a lab, keep the English and Japanese README files aligned on the experiment purpose, canonical outputs, reproduction commands, current results, and interpretation limits.

## Lab Expansion Policy

This repository is intended to grow by adding one `lab_xxx` directory per article or experiment.

Each lab should usually contain:

| Type | Content |
|---|---|
| `README.md` / `README.ja.md` | Canonical lab-level documentation |
| Input CSVs | Source data used for article validation |
| Python scripts | Analysis, figure generation, and article-summary generation code |
| Output directories | Reproducible CSV, Markdown, and PNG outputs |
| Article outlines | Draft article structure or text, when available |

The root README should not duplicate full experiment procedures. It should point readers to the relevant lab.

## Labs

| Lab | Topic | Input | English README | Japanese README | Main Output |
|---|---|---|---|---|---|
| `lab_1` | FX 240-minute moment analysis and edge exploration | USDJPY / EURUSD / AUDJPY 240-minute bars | [README](lab_1/README.md) | [日本語](lab_1/README.ja.md) | `lab_1/moment_analysis_outputs_2022plus/` |
| `lab_2` | Quantifying AUDJPY overbought and oversold conditions | AUDJPY 60-minute bars | [README](lab_2/README.md) | [日本語](lab_2/README.ja.md) | `lab_2/article_outputs/` |
| `lab_3` | FX Kelly criterion order risk management tool | No CSV; standalone HTML tool | [README](lab_3/README.md) | [日本語](lab_3/README.ja.md) | `lab_3/kelly_fx_position_size_tool.html` |
| `lab_4` | USDJPY 60-minute backtest overfitting and simplified PBO | USDJPY 60-minute bars | [README](lab_4/README.md) | [日本語](lab_4/README.ja.md) | `lab_4/results_summary.json`, `lab_4/figures/` |
| `lab_5` | USDJPY trend-following edge diagnostics | USDJPY 60-minute and 240-minute bars | [README](lab_5/README.md) | [日本語](lab_5/README.ja.md) | `lab_5/outputs/trend_following_ma_cross/`, `lab_5/outputs/article_figures/` |
| `lab_6` | BTC/ETH/SOL crypto crash-rebound diagnostics | BTCUSDT / ETHUSDT / SOLUSDT 240-minute bars | [README](lab_6/README.md) | [日本語](lab_6/README.ja.md) | `lab_6/outputs/crypto_crash_rebound_ohlcv/`, `lab_6/outputs/article_materials/` |
| `lab_7` | BTC crash rebound interaction model | BTC / Nasdaq / S&P 500 / Dow / DAX 240-minute bars plus BTCUSDT Funding Rate | [README](lab_7/README.md) | [日本語](lab_7/README.ja.md) | `lab_7/outputs/interaction_model/` |
| `lab_8` | BTC crash-filter Monte Carlo survival diagnostics | BTC / Nasdaq / S&P 500 / Dow / DAX 240-minute bars plus BTCUSDT Funding Rate | [README](lab_8/README.md) | [日本語](lab_8/README.ja.md) | `lab_8/outputs/monte_carlo/` |
| `lab_9` | AI model evaluation for USDJPY quant research | USDJPY 30-minute, 60-minute, and 240-minute bars plus shared prompt | [README](lab_9/README.md) | [日本語](lab_9/README.ja.md) | `lab_9/AI_MODEL_EVALUATION_SUMMARY.md`, `lab_9/gpt5_5pro/outputs/` |
| `lab_10` | BTC fragility diagnostics for fat-tail risk practice | BTC / Nasdaq / S&P 500 / Dow / DAX 240-minute bars plus BTCUSDT Funding Rate | [README](lab_10/README.md) | [日本語材料](lab_10/article_materials_btc_only/README.ja.md) | `lab_10/outputs/report/lab_10_experiment_report.md`, `lab_10/outputs/tables/fragility_matrix.csv` |
| `lab_11` | FX 2Y yield-spread trend filter | EURUSD / USDJPY daily prices, USD / EUR / JPY 2Y yields, and FX Nexus regime/cost context | [README](lab_11/README.md) | [日本語](lab_11/README.ja.md) | `lab_11/outputs/yield_spread_filter/` |
| `lab_12` | Portfolio diversification, covariance, and fat-tail risk | No external data; fixed-seed synthetic experiments | [README](lab_12/README.md) | [日本語](lab_12/README.ja.md) | `lab_12/figs/` |
| `lab_13` | Trend vs. drift: mathematical limits of drift extraction | No external data; fixed-seed synthetic markets | [README](lab_13/README.md) | [日本語](lab_13/README.ja.md) | `lab_13/results/` |
| `lab_14` | FX simulation of 13 famous technical methods (4 markets, 156 combinations) | USDJPY / EURUSD / EURJPY / AUDUSD 60-minute bars (price files not included) | [README](lab_14/README.md) | [日本語](lab_14/README.ja.md) | `lab_14/results/` |
| `lab_15` | Volatility forecasts and how to use them (position size, stop width, allocation, options) | Daily data for the US stock market, S&P 500, QQQ, DAX, FX, BTC, and VIX, plus 60-minute FX bars (price files not included) | [README](lab_15/README.md) | [日本語](lab_15/README.ja.md) | `lab_15/results/` |
| `lab_16` | Buying one put as stock insurance: a simulator and experiments on past markets | Daily S&P 500 / VIX / interest rate / dividend data (not included; downloaded by a script) | [README](lab_16/README.md) | [日本語](lab_16/README.ja.md) | `lab_16/put_price_tool.html`, `lab_16/results/` |

## lab_1 Summary

`lab_1` supports the Qiita article "[Quant Intro: Stop Predicting, Read the Distribution](https://qiita.com/tikeda123/items/f3bead031159ee8ca1bf)".

The lab examines FX return distributions before attempting directional prediction. It compares moment statistics, skewness, kurtosis, extreme returns, mean reversion after tail events, and future returns by volatility regime across USDJPY, EURUSD, and AUDJPY 240-minute bars.

| Item | Content |
|---|---|
| Details | [lab_1/README.md](lab_1/README.md) |
| Script | `lab_1/run_moment_analysis_edge_experiments.py` |
| Input data | `USDJPY240.csv`, `EURUSD240.csv`, `AUDJPY240.csv` |
| Canonical output | `lab_1/moment_analysis_outputs_2022plus/` |
| Role | Edge-candidate exploration, not a finished trading strategy |

## lab_2 Summary

`lab_2` supports the Qiita article "[How Quant Traders Judge Overbought and Oversold Conditions](https://qiita.com/tikeda123/items/8dfcc1c09e34d5304d49)".

The lab converts subjective ideas such as "too low" or "too high" into a 24-hour VWAP deviation Z-score and a rolling percentile of the latest 1-hour return, then checks whether price actually rebounds after those conditions.

| Item | Content |
|---|---|
| Details | [lab_2/README.md](lab_2/README.md) |
| Script | `lab_2/audjpy_overbought_oversold_article_experiment.py` |
| Article outline | `lab_2/quant_overbought_oversold_article_outline.md` |
| Input data | `AUDJPY60.csv` |
| Canonical output | `lab_2/article_outputs/` |
| Role | Quantifying overbought/oversold conditions and observing rebound candidate zones |

## lab_3 Summary

`lab_3` supports the Qiita article "[Practical Math for Reducing FX Ruin Risk: Turning Kelly into Stop Width and Order Size](https://qiita.com/tikeda123/items/d5e16444da576c545c43)".

The lab provides a standalone educational HTML tool that translates the Kelly criterion into maximum acceptable loss, order size, stop width, pip value, and margin usage. It also includes a ruin-resilience simulator.

| Item | Content |
|---|---|
| Details | [lab_3/README.md](lab_3/README.md) |
| HTML tool | `lab_3/kelly_fx_position_size_tool.html` |
| Article outline | `lab_3/fx_kelly_article_outline_with_tools.md` |
| Input data | None |
| Canonical output | Standalone HTML tool |
| Role | Educational pre-order risk check tool |

## lab_4 Summary

`lab_4` supports the Qiita article "[AI Makes Edge Discovery Easy, But Is That Backtest Real? How to Check Backtest Overfitting with PBO](https://qiita.com/tikeda123/items/fd589372f78ffa4c48fb)".

The lab demonstrates how to inspect backtest overfitting risk in the AI-assisted strategy-search era. It uses USDJPY 60-minute data, generates 144 moving-average crossover strategy candidates, and evaluates whether the strategy selected in-sample remains competitive out-of-sample.

| Item | Content |
|---|---|
| Details | [lab_4/README.md](lab_4/README.md) |
| Article | [English](https://qiita.com/tikeda123/items/fd589372f78ffa4c48fb) / [Japanese](https://qiita.com/tikeda123/items/ab7070663e8e002e785f) |
| Script | `lab_4/run_backtest_overfitting_experiment.py` |
| Article outlines | `lab_4/ai_edge_backtest_overfitting_outline.md`, `lab_4/backtest_overfitting_experiment_outline.md` |
| Input data | External `USDJPY60(29).csv` in tab-separated OHLCV format |
| Canonical output | `lab_4/results_summary.json`, `lab_4/experiment_report.md`, `lab_4/figures/` |
| Role | Educational simplified CSCV/PBO overfitting-risk check, not a production strategy |

## lab_5 Summary

`lab_5` supports the Qiita article "[トレンドフォローにエッジはあるのか――「遅れて入る」戦略がなぜ生き残るのか](https://qiita.com/tikeda123/items/e599112d88c912a86125)" and its English version, [Does Trend Following Have an Edge? — Why a Strategy That "Enters Late" Survives](https://qiita.com/tikeda123/items/be91a8ff85324c7c39a2).

The lab uses simple MA 20/80 crossover rules on USDJPY 60-minute and 240-minute bars to inspect whether trend following produces a cost-adjusted, right-tail-dependent PnL structure, and whether that structure survives a fixed 2025 OOS check.

| Item | Content |
|---|---|
| Details | [lab_5/README.md](lab_5/README.md) |
| Japanese | [lab_5/README.ja.md](lab_5/README.ja.md) |
| Article | [Japanese](https://qiita.com/tikeda123/items/e599112d88c912a86125) / [Does Trend Following Have an Edge? — Why a Strategy That "Enters Late" Survives](https://qiita.com/tikeda123/items/be91a8ff85324c7c39a2) |
| Scripts | `lab_5/run_trend_following_experiment.py`, `lab_5/run_trend_following_direction_ablation.py`, `lab_5/save_article_figures.py` |
| Article notes | `lab_5/trend_following_edge_article_outline_improved.md`, `lab_5/trend_following_experiment_analysis_and_discussion.md` |
| Input data | `lab_5/USDJPY60.csv`, `lab_5/USDJPY240.csv` |
| Canonical output | `lab_5/outputs/trend_following_ma_cross/`, `lab_5/outputs/trend_following_direction_ablation/`, `lab_5/outputs/article_figures/` |
| Role | Trend-following structure and OOS-failure diagnostics, not a production strategy |

## lab_6 Summary

`lab_6` supports the Japanese Qiita article "[仮想通貨市場のエッジはどこに潜むのか？──BTC・ETH・SOLの分布・急変動・Funding Rateから検証する](https://qiita.com/tikeda123/items/8975139eb3ffcc0a7d5a)" and the BTC/ETH/SOL crypto crash-rebound article work in `lab_6/BTC_ETH_SOL_crypto_quant_article_plan.docx.md`.

The lab examines whether lower-tail crypto crashes are short-term rebound candidates, or whether some crashes should be treated as falling-knife conditions. It starts from BTCUSDT, ETHUSDT, and SOLUSDT 240-minute OHLCV, then adds volatility regimes, next-open entry path risk, annual stability, Funding Rate, Open Interest, and liquidation-data availability.

| Item | Content |
|---|---|
| Details | [lab_6/README.md](lab_6/README.md) |
| Japanese | [lab_6/README.ja.md](lab_6/README.ja.md) |
| Article | [仮想通貨市場のエッジはどこに潜むのか？──BTC・ETH・SOLの分布・急変動・Funding Rateから検証する](https://qiita.com/tikeda123/items/8975139eb3ffcc0a7d5a) |
| Script | `lab_6/run_crypto_crash_rebound_experiment.py` |
| Article notes | `lab_6/BTC_ETH_SOL_crypto_quant_article_plan.docx.md`, `lab_6/crypto_crash_rebound_experiment_plan.md` |
| Input data | `lab_6/BTCUSDT240.csv`, `lab_6/ETHUSDT240.csv`, `lab_6/SOLUSDT240.csv` |
| Canonical output | `lab_6/outputs/crypto_crash_rebound_ohlcv/`, `lab_6/outputs/article_materials/` |
| Role | Crash-rebound candidate diagnostics and market-structure limitations, not a production strategy |

## lab_7 Summary

`lab_7` supports the Japanese Qiita article "[BTC急落は買いなのか？](https://qiita.com/tikeda123/items/c38b1dbc85d02f99c32c)" and its English version, [Is a BTC Crash a "Buy"?](https://qiita.com/tikeda123/items/ef9000ba3d9fd349fadb).

The lab tests whether BTC crashes should be treated as one uniform "buy the dip" category, or whether Funding Rate and the external risk environment can separate buyable crashes from crashes that should be avoided. It uses BTC, Nasdaq, S&P 500, Dow, and DAX 240-minute OHLCV data plus BTCUSDT Funding Rate history.

| Item | Content |
|---|---|
| Details | [lab_7/README.md](lab_7/README.md) |
| Japanese | [lab_7/README.ja.md](lab_7/README.ja.md) |
| Article | [BTC急落は買いなのか？](https://qiita.com/tikeda123/items/c38b1dbc85d02f99c32c) / [Is a BTC Crash a "Buy"?](https://qiita.com/tikeda123/items/ef9000ba3d9fd349fadb) |
| Script | `lab_7/run_interaction_model_experiment.py` |
| Article draft | `lab_7/BTC急落実験.pdf` |
| Input data | `lab_7/data/BTCUSD240.csv`, `lab_7/data/USATECHIDXUSD240.csv`, `lab_7/data/USA500IDXUSD240.csv`, `lab_7/data/USA30IDXUSD240.csv`, `lab_7/data/DEUIDXEUR240.csv`, `lab_7/data/funding_rate_history.csv` |
| Canonical output | `lab_7/outputs/interaction_model/` |
| Role | BTC crash condition-classification diagnostics, not a production strategy |

## lab_8 Summary

`lab_8` supports the Japanese Qiita article "[BTC急落は本当に買えるのか？ ── モンテカルロで見る最大DDと生存確率](https://qiita.com/tikeda123/items/00fd5022d0d0ca0c80d5)".

The lab stress-tests the BTC crash-filter candidates found in `lab_7`, especially `BTC crash x low Funding x external risk-on`, using Monte Carlo final-return, max-drawdown, drawdown-hit, leverage, and cost diagnostics. It focuses on whether an edge candidate can survive being traded repeatedly, not only whether it looked good in one historical order.

| Item | Content |
|---|---|
| Details | [lab_8/README.md](lab_8/README.md) |
| Japanese | [lab_8/README.ja.md](lab_8/README.ja.md) |
| Article | [BTC急落は本当に買えるのか？ ── モンテカルロで見る最大DDと生存確率](https://qiita.com/tikeda123/items/00fd5022d0d0ca0c80d5) |
| Script | `lab_8/run_monte_carlo_experiment.py` |
| Experiment design | `lab_8/実験設計ドキュメント.pdf` |
| Input data | `lab_8/data/BTCUSD240.csv`, `lab_8/data/USATECHIDXUSD240.csv`, `lab_8/data/USA500IDXUSD240.csv`, `lab_8/data/USA30IDXUSD240.csv`, `lab_8/data/DEUIDXEUR240.csv`, `lab_8/data/funding_rate_history.csv` |
| Canonical output | `lab_8/outputs/monte_carlo/` |
| Role | Monte Carlo survival and drawdown diagnostics, not a production strategy |

## lab_9 Summary

`lab_9` supports the Japanese Qiita article "[クオンツトレードに最適な生成AIはどれか？ ― Claude Fable5 / GPT 5.5 Pro / GPT 5.5 High をUSDJPY戦略開発で比較した](https://qiita.com/tikeda123/items/63e6882cacadbdce1bc4)".

The lab compares Claude Fable5, GPT 5.5 Pro, and GPT 5.5 High on the same USDJPY quant-research prompt. Each model was asked to diagnose the data, design simple explainable strategies, run WFO, account for costs, check robustness, compare against benchmarks, and reject the strategy if no durable OOS edge was found.

| Item | Content |
|---|---|
| Details | [lab_9/README.md](lab_9/README.md) |
| Japanese | [lab_9/README.ja.md](lab_9/README.ja.md) |
| Article | [クオンツトレードに最適な生成AIはどれか？ ― Claude Fable5 / GPT 5.5 Pro / GPT 5.5 High をUSDJPY戦略開発で比較した](https://qiita.com/tikeda123/items/63e6882cacadbdce1bc4) |
| Shared prompt | `lab_9/inputdata/prompto.md` |
| Input data | `lab_9/inputdata/USDJPY30.csv`, `lab_9/inputdata/USDJPY60.csv`, `lab_9/inputdata/USDJPY240.csv` |
| Canonical output | `lab_9/AI_MODEL_EVALUATION_SUMMARY.md`, `lab_9/gpt5_5pro/outputs/` |
| Role | AI model evaluation for quant-research workflow quality, not a production strategy |

## lab_10 Summary

`lab_10` supports the Japanese Qiita article "[ファットテールを織り込んだ\"つもり\"になっていないか](https://qiita.com/tikeda123/items/091519af64bd22367c2d)".

The lab turns the `lab_7` BTC crash condition candidate, especially `Funding low x risk-on`, into a fragility diagnostic package. It does not try to prove that BTC crashes are buyable. It checks where the attractive point estimate breaks under small-sample bootstrap uncertainty, crash-definition changes, 2022 stress-period slicing, cost stress, execution delay, risk-proxy changes, and levered MAE.

| Item | Content |
|---|---|
| Details | [lab_10/README.md](lab_10/README.md) |
| Japanese materials | [lab_10/article_materials_btc_only/README.ja.md](lab_10/article_materials_btc_only/README.ja.md) |
| Article | [ファットテールを織り込んだ"つもり"になっていないか](https://qiita.com/tikeda123/items/091519af64bd22367c2d) |
| Scripts | `lab_10/scripts/00_lab7_interaction_model_base.py`, `lab_10/scripts/02_btc_crash_fragility.py`, `lab_10/scripts/03_fragility_matrix.py` |
| Input data | `lab_10/data/lab_7/` |
| Canonical output | `lab_10/outputs/report/lab_10_experiment_report.md`, `lab_10/outputs/tables/fragility_matrix.csv`, `lab_10/article_materials_btc_minimal_ai/` |
| Role | Fat-tail and error-on-error fragility diagnostics, not a production strategy |

## lab_11 Summary

`lab_11` supports the Japanese Qiita article "[FXは2年金利差でどこまで説明できるのか？ ― 水準ではなく「変化の向き」で見るトレンドフィルター](https://qiita.com/tikeda123/items/2bf3c18cbec6b4f3527a)".

The lab tests whether 2-year sovereign yield spreads help explain EURUSD and USDJPY price trends. It compares yield-spread level, spread-change direction, price/rate alignment, divergence, and regime robustness while applying a T+1 leakage guard to yield features.

| Item | Content |
|---|---|
| Details | [lab_11/README.md](lab_11/README.md) |
| Japanese | [lab_11/README.ja.md](lab_11/README.ja.md) |
| Article | [FXは2年金利差でどこまで説明できるのか？ ― 水準ではなく「変化の向き」で見るトレンドフィルター](https://qiita.com/tikeda123/items/2bf3c18cbec6b4f3527a) |
| Script | `lab_11/run_yield_spread_experiment.py` |
| Article notes | `lab_11/article_base.md`, `lab_11/lab_base.md` |
| Input data | Local FX Nexus DuckDB plus Ministry of Finance historical JGB CSV |
| Canonical output | `lab_11/outputs/yield_spread_filter/` |
| Role | FX rate-spread environment filter diagnostics, not a production strategy |

## lab_12 Summary

`lab_12` supports the Japanese Qiita article "[「分散したつもり」の罠 — 共分散とファットテールから考えるポートフォリオリスク](https://qiita.com/tikeda123/items/125802e6ed4468c7037e)".

The lab uses five fixed-seed synthetic experiments to examine diversification limits under positive common correlation, regime-dependent covariance, slow volatility-estimate convergence under fat tails, lower-tail dependence, and strategies that share the same arithmetic mean and volatility but fail in different ways.

| Item | Content |
|---|---|
| Details | [lab_12/README.md](lab_12/README.md) |
| Japanese | [lab_12/README.ja.md](lab_12/README.ja.md) |
| Article | [「分散したつもり」の罠 — 共分散とファットテールから考えるポートフォリオリスク](https://qiita.com/tikeda123/items/125802e6ed4468c7037e) |
| Scripts | `lab_12/exp1_n_vs_correlation.py` through `lab_12/exp5_fat_tail_strategies.py` |
| Input data | None; synthetic data generated inside each script |
| Canonical output | `lab_12/figs/` |
| Role | Educational diversification and tail-risk diagnostics, not a production portfolio system |

## lab_13 Summary

`lab_13` supports the Japanese Qiita article "[なぜ、これほど明確なトレンドを予測できないのか？ ―― 金融市場におけるドリフト抽出の数学的限界](https://qiita.com/tikeda123/items/b39fbb2043abeac68f08)".

The lab verifies the article's claims with closed-form calculations and fixed-seed Monte Carlo simulations: how often zero-drift paths show a strong trend, why the next-day up probability stays near 51% even when the true drift is known, how many years of data are needed to detect an 8% drift, why minute bars add no drift information, and why even the optimal Kalman filter, which no tested estimator including machine-learning models beats, removes only about 7% of the drift MSE in a market whose drift changes over time.

| Item | Content |
|---|---|
| Details | [lab_13/README.md](lab_13/README.md) |
| Japanese | [lab_13/README.ja.md](lab_13/README.ja.md) |
| Article | [なぜ、これほど明確なトレンドを予測できないのか？ ―― 金融市場におけるドリフト抽出の数学的限界](https://qiita.com/tikeda123/items/b39fbb2043abeac68f08) |
| Article source | `lab_13/article/drift_article_qiita.md` |
| Scripts | `lab_13/v01_analytic.py` through `lab_13/v12_regime.py`, batch runner `lab_13/run_all.py` |
| Input data | None; synthetic markets generated inside each script |
| Canonical output | `lab_13/results/` |
| Role | Educational verification of drift-estimation limits, not a production strategy |

## lab_14 Summary

`lab_14` supports the Japanese Qiita article "[有名なテクニカル手法は、費用込みでほとんど利益が出ない ―― FX 4市場・156通りを16年分シミュレーションした結果](https://qiita.com/tikeda123/items/878ae3ff9d30dc46a94a)", on famous technical trading methods in FX.

The lab simulates 13 well-known methods, including the golden cross, MACD, and RSI, at their textbook settings on hourly, 4-hour, and daily bars in four FX markets over 16 years. After costs, capital shrank in 123 of 156 combinations, and no method-and-timeframe pair grew in all four markets.

| Item | Content |
|---|---|
| Details | [lab_14/README.md](lab_14/README.md) |
| Japanese | [lab_14/README.ja.md](lab_14/README.ja.md) |
| Article | [有名なテクニカル手法は、費用込みでほとんど利益が出ない ―― FX 4市場・156通りを16年分シミュレーションした結果](https://qiita.com/tikeda123/items/878ae3ff9d30dc46a94a) |
| Article manuscript | `lab_14/article/fx_technical_article_qiita.md` |
| Article outline | `lab_14/article/article_outline.ja.md` |
| Scripts | `lab_14/v01_simulate.py` through `lab_14/v11_diagrams.py`, batch runner `lab_14/run_all.py` |
| Input data | 60-minute bars for four markets; not included because redistribution rights are unconfirmed (`lab_14/data/README.md`) |
| Canonical output | `lab_14/results/` |
| Role | Educational test of well-known methods, not a trading strategy |

## lab_15 Summary

`lab_15` supports a Japanese Qiita article in preparation, "ボラティリティをどう使うのか ―― なぜMaxDDを下げる必要があるのか" (How to use volatility, and why drawdowns need to be smaller).

The lab asks whether volatility forecasts add profit and, if not, what they are good for, using 98 years of US stock returns and seven other series. Losses were tied to the part of volatility that the forecast missed, not to the part it predicted. Adjusting positions to the forecast could not be shown to raise profit; what it clearly did was even out the amount of risk taken. In the comparison from 1990, it also cut the largest fall from a peak from −55% with 100% stocks to −43%.

The lab also tests other uses: stop width and position size, allocation across markets, and a comparison with option prices. Holding equal amounts of money left most of the risk in one market. Setting stops directly from recent volatility missed the threshold fixed in advance in three of four FX markets.

| Item | Content |
|---|---|
| Details | [lab_15/README.md](lab_15/README.md) |
| Japanese | [lab_15/README.ja.md](lab_15/README.ja.md) |
| Article manuscript | `lab_15/article/article_usage_qiita.ja.md` |
| First outline | `lab_15/article/article_outline.ja.md` |
| Design of the usage experiments | `lab_15/DESIGN_usage.ja.md` |
| Scripts | `lab_15/v01_data_audit.py` through `lab_15/v17_usage_numbers.py`, batch runner `lab_15/run_all.py` |
| Input data | Price files behind the daily returns of eight series, the VIX, and 60-minute bars for four FX markets; not included because redistribution rights are unconfirmed (`lab_15/data/README.md`) |
| Canonical output | `lab_15/results/` |
| Role | Educational test of what volatility forecasts are good for, not a trading strategy |

## lab_16 Summary

`lab_16` supports the first part of a Japanese article series in preparation, "プットオプションを株の保険として使う" (Using put options as insurance for stocks).

The tool shows, by moving sliders, what it costs to protect an S&P 500 stock position with a single put option and where the loss stops. The code also reproduces what would have happened at each of 430 month-ends since 1990 and lets you change the conditions. Prices come from a model based on the VIX, not from market quotes.

| Item | Content |
|---|---|
| Details | [lab_16/README.md](lab_16/README.md) |
| Japanese | [lab_16/README.ja.md](lab_16/README.ja.md) |
| HTML tool | [Open in the browser](https://tikeda123.github.io/article_lab/lab_16/put_price_tool.html) (`lab_16/put_price_tool.html`) |
| Experiment code | `lab_16/v01_data_check.py` to `lab_16/v05_article_numbers.py`; batch runner `lab_16/run_all.py` |
| Try other conditions | `lab_16/experiment.py` |
| Check script | `lab_16/check_prices.py` |
| Input data | S&P 500, VIX, VIX3M, Treasury bill yield, and dividends. Not included because they may not be redistributed; `lab_16/get_data.py` downloads them (`lab_16/data/README.md`) |
| Canonical output | Standalone HTML tool and `lab_16/results/` |
| Article manuscript | `lab_16/article/put_insurance_part1_qiita.md` (figures in `lab_16/article/images/`) |
| Role | Educational tool for understanding options as insurance, not a trading strategy |

## Usage

Start with the README for the lab you want to inspect.

```bash
sed -n '1,220p' lab_1/README.md
sed -n '1,220p' lab_2/README.md
sed -n '1,220p' lab_3/README.md
sed -n '1,220p' lab_4/README.md
sed -n '1,220p' lab_5/README.md
sed -n '1,220p' lab_6/README.md
sed -n '1,220p' lab_7/README.md
sed -n '1,220p' lab_8/README.md
sed -n '1,220p' lab_9/README.md
sed -n '1,220p' lab_10/README.md
sed -n '1,220p' lab_11/README.md
sed -n '1,220p' lab_12/README.md
sed -n '1,220p' lab_13/README.md
sed -n '1,220p' lab_14/README.md
sed -n '1,220p' lab_15/README.md
sed -n '1,220p' lab_16/README.md
```

Use the Japanese files when working directly with the Japanese Qiita article text.

```bash
sed -n '1,220p' lab_1/README.ja.md
sed -n '1,220p' lab_2/README.ja.md
sed -n '1,220p' lab_3/README.ja.md
sed -n '1,220p' lab_4/README.ja.md
sed -n '1,220p' lab_5/README.ja.md
sed -n '1,220p' lab_6/README.ja.md
sed -n '1,220p' lab_7/README.ja.md
sed -n '1,220p' lab_8/README.ja.md
sed -n '1,220p' lab_9/README.ja.md
sed -n '1,220p' lab_10/article_materials_btc_only/README.ja.md
sed -n '1,220p' lab_11/README.ja.md
sed -n '1,220p' lab_12/README.ja.md
sed -n '1,220p' lab_13/README.ja.md
sed -n '1,220p' lab_14/README.ja.md
sed -n '1,220p' lab_15/README.ja.md
sed -n '1,220p' lab_16/README.ja.md
```

For regeneration, use the commands documented in each lab README.

```bash
python lab_1/run_moment_analysis_edge_experiments.py
python lab_2/audjpy_overbought_oversold_article_experiment.py
```

`lab_3` is a standalone HTML tool. To inspect it through a local HTTP server:

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open:

```text
http://127.0.0.1:8765/lab_3/kelly_fx_position_size_tool.html
```

For `lab_4`, provide the source USDJPY 60-minute CSV explicitly.

```bash
python lab_4/run_backtest_overfitting_experiment.py \
  --input /path/to/USDJPY60\(29\).csv \
  --outdir /tmp/lab4_pbo_check
```

For `lab_5`, the input CSVs are included under `lab_5/`.

```bash
python lab_5/run_trend_following_experiment.py \
  --output-dir /tmp/lab5_trend_following_check
```

For `lab_6`, the input CSVs are included under `lab_6/`.

```bash
python lab_6/run_crypto_crash_rebound_experiment.py \
  --output-dir /tmp/lab6_crypto_crash_rebound_check
```

For `lab_7`, the input CSVs are included under `lab_7/data/`.

```bash
python lab_7/run_interaction_model_experiment.py
```

The current `lab_7` script writes directly to `lab_7/outputs/interaction_model/`.

For `lab_8`, the input CSVs are included under `lab_8/data/`.

```bash
python3 lab_8/run_monte_carlo_experiment.py
```

The current `lab_8` script writes directly to `lab_8/outputs/monte_carlo/`.

For `lab_9`, start from the model-evaluation summary. The GPT 5.5 Pro and GPT 5.5 High scripts also support repository-relative re-runs.

```bash
sed -n '1,220p' lab_9/AI_MODEL_EVALUATION_SUMMARY.md
python3 lab_9/gpt5_5pro/usdjpy_wfo_quant_research.py \
  --files lab_9/inputdata/USDJPY30.csv lab_9/inputdata/USDJPY60.csv lab_9/inputdata/USDJPY240.csv \
  --outdir /tmp/lab9_gpt55pro_check
```

For `lab_10`, the input CSVs are included under `lab_10/data/lab_7/`.

```bash
/Users/toikeda/miniconda3/bin/python lab_10/scripts/00_lab7_interaction_model_base.py
/Users/toikeda/miniconda3/bin/python lab_10/scripts/02_btc_crash_fragility.py
/Users/toikeda/miniconda3/bin/python lab_10/scripts/03_fragility_matrix.py
```

For `lab_11`, regeneration depends on the local FX Nexus DuckDB and downloads the Ministry of Finance historical JGB CSV.

```bash
python3 lab_11/run_yield_spread_experiment.py
```

The current `lab_11` script writes directly to `lab_11/outputs/yield_spread_filter/`.

For `lab_12`, no external market data is required. Run the five independent synthetic experiments from the repository root.

```bash
python3 lab_12/exp1_n_vs_correlation.py
python3 lab_12/exp2_regime_correlation.py
python3 lab_12/exp3_sample_variance_stability.py
python3 lab_12/exp4_tail_dependence.py
python3 lab_12/exp5_fat_tail_strategies.py
```

The scripts write the article figures directly to `lab_12/figs/`.

For `lab_13`, no external market data is required. Run all twelve verification scripts from the repository root.

```bash
python3 lab_13/run_all.py
```

The runner writes figures, CSVs, and per-script logs directly to `lab_13/results/`.

For `lab_14`, place the 60-minute bars of the four markets in `lab_14/data/`, then run all eleven scripts. Without the price files, the runner executes only the scripts that work from the canonical CSVs.

```bash
python3 lab_14/run_all.py
```

The runner writes figures, CSVs, and per-script logs directly to `lab_14/results/`.

For `lab_15`, place the price files in `lab_15/data/`, then run all 17 scripts. Without the price files, the runner executes only the code checks on synthetic markets and the number checks.

```bash
python3 lab_15/run_all.py
```

The runner writes figures, CSVs, and per-script logs directly to `lab_15/results/`.

For `lab_16`, open the [published page](https://tikeda123.github.io/article_lab/lab_16/put_price_tool.html) or open `lab_16/put_price_tool.html` directly in a browser. For the past-market experiments, download the data first. Only the figures need matplotlib.

```bash
python3 lab_16/get_data.py
python3 lab_16/experiment.py --down 5 10 15 20
python3 lab_16/run_all.py
```

The price check for the simulator needs only the Python standard library and Node.js.

```bash
python3 lab_16/check_prices.py
```

When a script exposes `--output-dir` or `--outdir`, write to a temporary output directory instead of overwriting canonical outputs.

## Maintenance Policy

- Keep `README.md` as the English entry point.
- Keep `README.ja.md` as the Japanese companion documentation.
- Keep the root README focused on the index and lab list.
- Put experiment details, reproduction commands, current results, and caveats in each lab README.
- Store regenerable outputs in a dedicated output path inside each lab.
- Add new articles or experiments as `lab_17`, `lab_18`, and so on.
- Cite article numbers from canonical output CSV, JSON, or Markdown files, not from hand-written summaries alone.
