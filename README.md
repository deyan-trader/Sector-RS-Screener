# Sector Relative-Strength Screener

A small Python tool for the **first filtering step** when looking for stocks: it finds the
strongest sectors of the US market and then ranks their largest stocks by **relative
strength (RS)** - against the S&P 500 and against their own sector.

> Educational project. Not investment advice. A high score is a filter for further
> research, not a buy signal.

![Example chart](docs/example_chart.png)

## What it does

1. Downloads 12 months of daily prices for the S&P 500 and the 11 sector ETFs (XLK, XLF, XLE, ...).
2. Ranks the sectors by their return **over the S&P 500** (12-month and 3-month).
3. Takes the top 3 sectors and the 10 largest holdings of each sector ETF.
4. For every stock calculates:
   - return vs the S&P 500 (12m and 3m)
   - return vs the sector (average of the 10 stocks, 12m and 3m)
   - the RS line (stock / S&P 500) and whether it is above its 50-day average
5. Gives each stock a **status** and a **score from 0 to 10**, and saves a CSV table and a chart.

### Status

| Status | Meaning |
|---|---|
| Leader | Beats the S&P 500 over both 12 months and 3 months |
| Fading | Beats the S&P 500 over 12 months, but not over the last 3 |
| Improving | Lags over 12 months, but beats the S&P 500 over the last 3 |
| Weak | Lags the S&P 500 on both horizons |

**Candidate** = Leader that is also above its sector average over the last 3 months.

### Score (0-10)

| Condition | Points |
|---|---|
| 3-month return above the S&P 500 | 3 |
| 12-month return above the S&P 500 | 2 |
| 3-month return above the sector average | 2 |
| 12-month return above the sector average | 1 |
| RS line above its 50-day average | 2 |

The weights are a simple starting point - change them in `analyze_sector()`.

## Install and run

```bash
pip install -r requirements.txt
python rs_screener.py
```

Use `python rs_screener.py --no-show` to save the chart without opening a window.
Results are written to the `output/` folder (`RS_<date>.csv` and `RS_<date>.png`).

Requires a recent `yfinance` (the ETF holdings come from `Ticker.funds_data`). If it fails,
run `pip install --upgrade yfinance`.

## Example output

Excerpt from a run on 14 Dec 2026 (Health Care):

| Ticker | 12m % | 3m % | 12m vs S&P | 3m vs S&P | Score | Status |
|---|---|---|---|---|---|---|
| AMGN | 49.8 | 27.1 | 47.3 | 35.1 | 10 | Leader |
| GILD | 35.7 | 9.1 | 33.2 | 17.0 | 10 | Leader |
| ABBV | 29.8 | 9.6 | 27.3 | 17.5 | 10 | Leader |
| LLY | 29.1 | 20.1 | 26.7 | 28.1 | 10 | Leader |
| UNH | 2.2 | -9.0 | -0.2 | -1.1 | 0 | Weak |

## Limitations

- Uses **current** ETF holdings, so the history has survivorship bias.
- Price-based only: no fundamentals, valuation or news.
- The sector benchmark is an equal-weight average of 10 stocks, not the ETF itself, because
  cap-weighted ETFs are dominated by a few mega caps.
- When the whole market falls, defensive stocks can look "strong" only because they fall less.
- Yahoo Finance data is unofficial and can change or have gaps.
- The score does not include a market-direction filter.

## License

MIT - see [LICENSE](LICENSE).
