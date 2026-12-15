"""Sector relative-strength screener.

1. Ranks the 11 S&P 500 sector ETFs against the S&P 500 over the last 12 months.
2. Takes the top sectors and pulls the largest holdings of each sector ETF.
3. Scores every stock by its relative strength (RS) versus the S&P 500 and
   versus its own sector, and saves a CSV table and RS-line charts.

Data comes from Yahoo Finance via the `yfinance` package.
Educational tool - not investment advice.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import yfinance as yf

# ----------------------------------------------------------------- settings
BENCHMARK = "^GSPC"  # S&P 500 on Yahoo Finance
SECTOR_ETFS = {
    "XLK": "Technology",
    "XLF": "Financials",
    "XLE": "Energy",
    "XLV": "Health Care",
    "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples",
    "XLI": "Industrials",
    "XLB": "Materials",
    "XLU": "Utilities",
    "XLRE": "Real Estate",
    "XLC": "Communication Services",
}
PERIOD = "1y"        # look-back window for prices
DAYS_3M = 63         # trading days in about 3 months
MA_WINDOW = 50       # moving average of the RS line
TOP_SECTORS = 3      # how many sectors to analyse
TOP_HOLDINGS = 10    # stocks taken from each sector ETF
OUTPUT_DIR = Path(__file__).with_name("output")


# --------------------------------------------------------------------- data
def download_closes(tickers):
    """Adjusted daily closes for the given tickers (one column per ticker)."""
    return yf.download(
        tickers, period=PERIOD, interval="1d", auto_adjust=True, progress=False
    )["Close"]


def period_returns(closes):
    """Return (12-month %, 3-month %) for every column."""
    r12 = (closes.iloc[-1] / closes.iloc[0] - 1) * 100
    r3 = (closes.iloc[-1] / closes.iloc[-DAYS_3M - 1] - 1) * 100
    return r12, r3


def get_holdings(etf):
    """Ticker symbols of the largest holdings of a sector ETF."""
    try:
        top = yf.Ticker(etf).funds_data.top_holdings
        return [s.replace(".", "-") for s in top.index[:TOP_HOLDINGS]]  # BRK.B -> BRK-B
    except Exception as exc:
        print(f"Could not fetch holdings of {etf}: {exc}")
        return []


# ------------------------------------------------------------------ ranking
def rank_sectors():
    """Rank sector ETFs by 12-month return over the S&P 500."""
    closes = download_closes([BENCHMARK] + list(SECTOR_ETFS)).dropna()
    r12, r3 = period_returns(closes)
    etfs = list(SECTOR_ETFS)

    table = pd.DataFrame(
        {"Sector": pd.Series(SECTOR_ETFS), "12m %": r12[etfs], "3m %": r3[etfs]}
    )
    table["12m vs S&P"] = table["12m %"] - r12[BENCHMARK]
    table["3m vs S&P"] = table["3m %"] - r3[BENCHMARK]
    table = table.sort_values("12m vs S&P", ascending=False).round(1)
    return table, closes, r12[BENCHMARK], r3[BENCHMARK]


def status(row):
    """Label a stock by its relative strength on both horizons."""
    if row["12m vs S&P"] > 0 and row["3m vs S&P"] > 0:
        return "Leader"
    if row["12m vs S&P"] > 0:
        return "Fading"
    if row["3m vs S&P"] > 0:
        return "Improving"
    return "Weak"


def analyze_sector(etf, tickers, stock_closes, index_close, sp12, sp3):
    """Relative-strength table for the stocks of one sector."""
    names = [s for s in tickers if s in stock_closes.columns]
    r12, r3 = period_returns(stock_closes[names])

    # RS line = stock price / S&P 500 price
    rs = stock_closes[names].div(index_close, axis=0)
    above_ma = rs.iloc[-1] > rs.rolling(MA_WINDOW).mean().iloc[-1]

    t = pd.DataFrame({"12m %": r12, "3m %": r3})
    t["12m vs S&P"] = t["12m %"] - sp12
    t["3m vs S&P"] = t["3m %"] - sp3
    t["12m vs sector"] = t["12m %"] - t["12m %"].mean()  # sector = equal-weight average
    t["3m vs sector"] = t["3m %"] - t["3m %"].mean()

    # Score 0-10: 3m vs S&P 3, 12m vs S&P 2, 3m vs sector 2, 12m vs sector 1, RS above MA 2
    t["Score"] = (
        (t["3m vs S&P"] > 0) * 3
        + (t["12m vs S&P"] > 0) * 2
        + (t["3m vs sector"] > 0) * 2
        + (t["12m vs sector"] > 0) * 1
        + above_ma * 2
    )
    t["RS above MA50"] = above_ma.map({True: "YES", False: ""})
    t["Status"] = t.apply(status, axis=1)
    t["Candidate"] = ((t["Status"] == "Leader") & (t["3m vs sector"] > 0)).map(
        {True: "YES", False: ""}
    )
    t = t.sort_values(["Score", "12m vs S&P"], ascending=False).round(1)
    t.index.name = "Ticker"
    return t


# ------------------------------------------------------------------- output
def save_csv(all_table, last_date):
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"RS_{last_date}.csv"
    all_table.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def plot_candidates(all_table, stock_closes, index_close, sectors, path, show):
    """One panel per sector: RS lines of the candidates, rebased to 100."""
    rs = stock_closes.div(index_close, axis=0)
    fig, axes = plt.subplots(1, len(sectors), figsize=(6 * len(sectors), 5), squeeze=False)
    for ax, etf in zip(axes[0], sectors):
        cand = all_table[(all_table["Sector"] == etf) & (all_table["Candidate"] == "YES")]
        for ticker in cand["Ticker"]:
            ax.plot(rs.index, rs[ticker] / rs[ticker].iloc[0] * 100, label=ticker)
        ax.axhline(100, color="gray", linestyle="--", linewidth=1)
        ax.set_title(f"{etf} - RS vs S&P 500 (start = 100)")
        ax.grid(alpha=0.3)
        if len(cand) > 0:
            ax.legend()
    fig.autofmt_xdate()
    fig.savefig(path, dpi=120, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


# --------------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser(description="Sector relative-strength screener")
    parser.add_argument("--no-show", action="store_true", help="save the chart without opening a window")
    args = parser.parse_args()

    sector_table, closes, sp12, sp3 = rank_sectors()
    print(f"Candles: {len(closes)}  ({closes.index[0].date()} -> {closes.index[-1].date()})")
    print(f"S&P 500: 12m {sp12:.1f}%  |  3m {sp3:.1f}%\n")
    print(sector_table.to_string())

    top = list(sector_table.index[:TOP_SECTORS])
    print("\nTop sectors:", ", ".join(top))

    holdings = {etf: get_holdings(etf) for etf in top}
    all_stocks = sorted({s for names in holdings.values() for s in names})
    stock_closes = download_closes(all_stocks).reindex(closes.index).dropna(axis=1)

    missing = set(all_stocks) - set(stock_closes.columns)
    if missing:
        print("Skipped (incomplete data):", ", ".join(sorted(missing)))

    results = []
    for etf, tickers in holdings.items():
        if not tickers:
            continue
        t = analyze_sector(etf, tickers, stock_closes, closes[BENCHMARK], sp12, sp3)
        print(f"\n{etf} - {SECTOR_ETFS[etf]}")
        print(t.to_string())
        t.insert(0, "Sector", etf)
        results.append(t.reset_index())

    all_table = pd.concat(results, ignore_index=True)
    last_date = closes.index[-1].date()
    csv_path = save_csv(all_table, last_date)
    png_path = csv_path.with_suffix(".png")
    plot_candidates(all_table, stock_closes, closes[BENCHMARK], top, png_path, not args.no_show)

    print(f"\nCSV saved to:   {csv_path}")
    print(f"Chart saved to: {png_path}")


if __name__ == "__main__":
    main()
