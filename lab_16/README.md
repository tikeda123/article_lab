# lab_16: Put Insurance Simulator — What One Put Costs and How Much It Protects

日本語: [README.ja.md](README.ja.md)

An educational HTML tool that shows what it costs to protect an S&P 500 stock position with a single put option, and where the loss stops. It supports the first part of a Japanese article series in preparation, "プットオプションを株の保険として使う" (Using put options as insurance for stocks).

This is not a trading strategy or investment advice. Prices come from a model based on the VIX. They are not market quotes.

## Open the Tool

**[Open the simulator](https://tikeda123.github.io/article_lab/lab_16/put_price_tool.html)**

It runs in the browser. Nothing needs to be installed and no market data is required. To keep a copy, save [put_price_tool.html](put_price_tool.html) and open it in a browser. Your inputs never leave the page. Only the fonts are loaded from Google Fonts, and the tool also works offline. The screen is in Japanese; the tables below translate the labels.

## Files

| File | Content |
|---|---|
| `put_price_tool.html` | The tool: HTML, CSS, and JavaScript in one file |
| `check_prices.py` | Checks the prices against a separately written calculation |
| `README.md` / `README.ja.md` | Documentation (English / Japanese) |

## How to Use It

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

## Pricing Method

1. Estimate VIX3M (about three months) from the VIX (30 days): `4.8324 + 0.842999 × VIX`.
2. Interpolate between 30 and 93 days. Beyond 93 days, move toward an assumed long-run level of 23%.
3. Raise the volatility as the strike moves away from the index level. The size of this skew was set to match the performance of Cboe indexes that keep buying 30-day and 90-day puts (such as PPUT and PPUT3M).
4. Put that volatility into the Black-Scholes formula. Time to expiry is days ÷ 365.

Before expiry, profit and loss assume that the VIX rises 1.5 points for each 1% fall in stocks. When stocks rise, it falls at 0.3 times that rate.

## Check

Run from the repository root. It needs only the Python standard library and Node.js.

```bash
python3 lab_16/check_prices.py
```

The script compares the tool's prices with a separately written Python calculation in 2,176 cases and verifies the numbers in the table above.

## Limits

- One-year prices have not been checked against market quotes. Bid-ask spreads also widen sharply in a crash.
- One XSP contract (the small S&P 500 option) covers about $73,450 of stocks. You cannot buy protection for only $10,000, so read the percentages rather than the dollar amounts.
- The default S&P 500 level, interest rate, and dividend yield are from around November 30, 2026. They do not update.
- The tool covers a single purchase. It does not cover buying again after expiry or historical performance.
- Commissions, taxes, currency effects, and dividends and interest along the way are not included.

## Data

No market data files are included. Historical S&P 500 and VIX data may not be redistributed, and the tool does not use them.

## Feedback

Corrections to the formulas, the screen, or the text are welcome, as are differences you find against actual quotes.
