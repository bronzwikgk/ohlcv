"""
nse_symbols_and_yahoo_check.py

Two jobs, one file:

  1. Build the full NSE symbol master from the official NSE archives and write
     it to data_list/nse_symbols.csv.
     Two endpoints are needed -- EQUITY_L.csv has no ETFs, so the ETF list is
     merged on top of it.

  2. Pull OHLCV + Adj Close for a sample of symbols from Yahoo Finance and
     check it against the repaired corpus at
     D:\\0dot1_Aug_2016_master\\data\\mstock_mtf_daily_data.

Why the comparison is split into two parts: Yahoo and the corpus both use
back-adjusted prices, but each normalises to its own "last date", so absolute
Adj Close can legitimately differ. Raw OHLCV must match closely; Adj Close is
compared through the Adj/Close ratio, which is normalisation independent.

Usage:
    python nse_symbols_and_yahoo_check.py
    python nse_symbols_and_yahoo_check.py --symbols RELIANCE,TCS,GOLDAXIS.NS
    python nse_symbols_and_yahoo_check.py --limit 25 --start 2024-01-01
"""

import argparse
import csv
import io
import os
import sys
import time

import pandas as pd
import requests

REPO = r"E:\github\ohlcv"
DATA_LIST_DIR = os.path.join(REPO, "data_list")
DATA_DIR = os.path.join(REPO, "data")
CORPUS_DIR = r"D:\0dot1_Aug_2016_master\data\mstock_mtf_daily_data"

SYMBOL_CSV = os.path.join(DATA_LIST_DIR, "nse_symbols.csv")
YAHOO_CSV = os.path.join(DATA_DIR, "yahoo_ohlcv_sample.csv")
CHECK_CSV = os.path.join(DATA_DIR, "yahoo_vs_corpus_check.csv")

NSE_EQUITY_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
NSE_ETF_URL = "https://nsearchives.nseindia.com/content/equities/eq_etfseclist.csv"

YAHOO_SUFFIX = ".NS"

# Symbols worth checking by default: two large caps, the two gold ETFs that
# carry the ratio break, and one ETF with a short history.
DEFAULT_SYMBOLS = ["RELIANCE", "TCS", "GOLDAXIS", "GOLDBEES", "MID150BEES"]

NSE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Referer": "https://www.nseindia.com/",
    "Accept": "text/csv,*/*",
}


def log(message):
    print(message, flush=True)


def nse_session():
    session = requests.Session()
    session.headers.update(NSE_HEADERS)
    return session


def fetch_nse_csv(session, url, attempts=3):
    """GET an NSE archive CSV and return rows with whitespace-stripped keys."""
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            response = session.get(url, timeout=45)
            if response.status_code != 200:
                raise RuntimeError("HTTP %s" % response.status_code)
            reader = csv.DictReader(io.StringIO(response.text))
            rows = []
            for raw in reader:
                row = {}
                for key, value in raw.items():
                    if key is None:
                        continue
                    row[key.strip()] = value.strip() if isinstance(value, str) else value
                rows.append(row)
            if not rows:
                raise RuntimeError("empty response body")
            return rows
        except Exception as error:
            last_error = error
            if attempt < attempts:
                time.sleep(2 * attempt)
    raise RuntimeError("failed to fetch %s: %s" % (url, last_error))


def build_symbol_master():
    """Merge the NSE equity list and the NSE ETF list into one symbol master."""
    session = nse_session()

    equities = fetch_nse_csv(session, NSE_EQUITY_URL)
    log("  equity list : %d rows" % len(equities))
    time.sleep(1)
    etfs = fetch_nse_csv(session, NSE_ETF_URL)
    log("  etf list    : %d rows" % len(etfs))

    master = {}

    for row in equities:
        symbol = (row.get("SYMBOL") or "").strip()
        if not symbol:
            continue
        master[symbol] = {
            "Symbol": symbol,
            "Company Name": row.get("NAME OF COMPANY", ""),
            "Series": row.get("SERIES", ""),
            "ISIN": row.get("ISIN NUMBER", ""),
            "Listing Date": row.get("DATE OF LISTING", ""),
            "Market Lot": row.get("MARKET LOT", ""),
            "Face Value": row.get("FACE VALUE", ""),
            "Underlying": "",
            "Source": "EQUITY",
        }

    etf_added = 0
    for row in etfs:
        symbol = (row.get("Symbol") or "").strip()
        if not symbol or symbol in master:
            continue
        etf_added += 1
        master[symbol] = {
            "Symbol": symbol,
            "Company Name": row.get("SecurityName", ""),
            "Series": "ETF",
            "ISIN": row.get("ISINNumber", ""),
            "Listing Date": row.get("DateofListing", ""),
            "Market Lot": row.get("MarketLot", ""),
            "Face Value": row.get("FaceValue", ""),
            "Underlying": row.get("Underlying Key", ""),
            "Source": "ETF",
        }

    log("  merged      : %d unique symbols (%d added from ETF list)"
        % (len(master), etf_added))

    fields = ["Symbol", "Company Name", "Series", "ISIN", "Listing Date",
              "Market Lot", "Face Value", "Underlying", "Source"]
    ordered = [master[key] for key in sorted(master)]
    os.makedirs(DATA_LIST_DIR, exist_ok=True)
    with open(SYMBOL_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(ordered)
    log("  wrote       : %s" % SYMBOL_CSV)
    return master


def corpus_symbols():
    if not os.path.isdir(CORPUS_DIR):
        return set()
    return {name[:-4] for name in os.listdir(CORPUS_DIR)
            if name.lower().endswith(".csv")}


def report_coverage(master):
    """How much of the local corpus does the NSE master actually cover?"""
    local = corpus_symbols()
    if not local:
        log("  corpus dir not found, skipping coverage report")
        return
    covered = local & set(master)
    missing = sorted(local - set(master))
    log("  corpus symbols        : %d" % len(local))
    log("  covered by NSE master : %d" % len(covered))
    log("  not found on NSE      : %d %s"
        % (len(missing), missing[:20] if missing else ""))


def load_corpus_series(symbol):
    """Read one corpus CSV into a date-indexed frame, or None when absent."""
    path = os.path.join(CORPUS_DIR, symbol + ".csv")
    if not os.path.isfile(path):
        return None
    frame = pd.read_csv(path)
    if "Date" not in frame.columns:
        return None
    frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
    frame = frame.dropna(subset=["Date"]).set_index("Date")
    return frame


def fetch_yahoo(symbol, start, end):
    """Download one NSE symbol from Yahoo with both raw Close and Adj Close."""
    import yfinance as yf

    ticker = symbol if symbol.endswith(YAHOO_SUFFIX) else symbol + YAHOO_SUFFIX
    try:
        history = yf.Ticker(ticker).history(
            start=start, end=end, auto_adjust=False, actions=False
        )
    except Exception as error:
        log("  %-12s FETCH FAILED: %s" % (symbol, error))
        return None

    if history is None or history.empty:
        log("  %-12s no rows returned" % symbol)
        return None

    frame = history.copy()
    frame.index = pd.to_datetime(frame.index).tz_localize(None).normalize()
    frame = frame[~frame.index.duplicated(keep="first")]
    keep = [c for c in ("Open", "High", "Low", "Close", "Adj Close", "Volume")
            if c in frame.columns]
    frame = frame[keep]
    frame.insert(0, "Symbol", symbol)
    frame.index.name = "Date"
    log("  %-12s %d rows  %s .. %s" % (symbol, len(frame),
                                       frame.index.min().date(),
                                       frame.index.max().date()))
    return frame


def compare(symbol, yahoo, price_tolerance, ratio_tolerance):
    """Row-by-row check of Yahoo against the corpus. Returns a findings frame."""
    corpus = load_corpus_series(symbol)
    if corpus is None:
        log("  %-12s no corpus file, Yahoo rows kept as reference only" % symbol)
        return pd.DataFrame()

    overlap = yahoo.index.intersection(corpus.index)
    log("  %-12s overlap %d of %d yahoo rows"
        % (symbol, len(overlap), len(yahoo)))

    if overlap.empty:
        return pd.DataFrame()

    left = yahoo.loc[overlap]
    right = corpus.loc[overlap]

    rows = []
    for date in overlap:
        record = {"Date": date.date().isoformat(), "Symbol": symbol}
        for column in ("Open", "High", "Low", "Close", "Volume"):
            yv = left[column].iloc[0] if column in left else None
            cv = right[column].iloc[0] if column in right else None
            record["yahoo_" + column] = yv
            record["corpus_" + column] = cv
            if pd.isna(yv) or pd.isna(cv):
                record["delta_" + column] = None
                record["rel_" + column] = None
            else:
                record["delta_" + column] = float(cv) - float(yv)
                record["rel_" + column] = (
                    abs(float(cv) - float(yv)) / max(abs(float(yv)), 1e-9)
                )

        y_adj = left["Adj Close"].iloc[0] if "Adj Close" in left else None
        c_adj = right["Adj Close"].iloc[0] if "Adj Close" in right else None
        y_close = left["Close"].iloc[0] if "Close" in left else None
        c_close = right["Close"].iloc[0] if "Close" in right else None

        record["yahoo_adj"] = y_adj
        record["corpus_adj"] = c_adj
        y_ratio = (float(y_adj) / float(y_close)
                   if pd.notna(y_adj) and pd.notna(y_close) and float(y_close) else None)
        c_ratio = (float(c_adj) / float(c_close)
                   if pd.notna(c_adj) and pd.notna(c_close) and float(c_close) else None)
        record["yahoo_adj_ratio"] = y_ratio
        record["corpus_adj_ratio"] = c_ratio
        record["adj_ratio_delta"] = (
            None if y_ratio is None or c_ratio is None else c_ratio - y_ratio
        )
        rows.append(record)

    frame = pd.DataFrame(rows)

    price_bad = frame[frame["rel_Close"] > price_tolerance] \
        if "rel_Close" in frame else frame.iloc[0:0]
    ratio_bad = frame[frame["adj_ratio_delta"].abs() > ratio_tolerance] \
        if "adj_ratio_delta" in frame else frame.iloc[0:0]

    log("  %-12s close mismatches %d, adj-ratio mismatches %d (of %d)"
        % (symbol, len(price_bad), len(ratio_bad), len(frame)))

    for _, bad in price_bad.head(5).iterrows():
        log("      CLOSE %s yahoo=%.4f corpus=%.4f rel=%.4f%%"
            % (bad["Date"], bad["yahoo_Close"], bad["corpus_Close"],
               bad["rel_Close"] * 100))
    for _, bad in ratio_bad.head(5).iterrows():
        log("      ADJ   %s yahoo=%.6f corpus=%.6f"
            % (bad["Date"], bad["yahoo_adj_ratio"], bad["corpus_adj_ratio"]))

    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--symbols", default="",
                        help="comma separated NSE symbols, defaults to a small sample")
    parser.add_argument("--limit", type=int, default=0,
                        help="take the first N symbols from the master list instead")
    parser.add_argument("--start", default="2024-01-01")
    parser.add_argument("--end", default="")
    parser.add_argument("--price-tol", type=float, default=0.002,
                        help="relative tolerance for raw OHLCV, default 0.2%%")
    parser.add_argument("--ratio-tol", type=float, default=0.01,
                        help="absolute tolerance on Adj/Close ratio, default 1%%")
    parser.add_argument("--skip-symbols", action="store_true",
                        help="only build the symbol master, skip Yahoo")
    parser.add_argument("--skip-master", action="store_true",
                        help="skip rebuilding the NSE symbol master")
    args = parser.parse_args()

    log("=" * 70)
    log("STEP 1  NSE symbol master")
    log("=" * 70)
    master = {}
    if args.skip_master:
        if os.path.isfile(SYMBOL_CSV):
            with open(SYMBOL_CSV, newline="", encoding="utf-8") as handle:
                for row in csv.DictReader(handle):
                    master[row["Symbol"]] = row
            log("  loaded existing master: %d symbols" % len(master))
        else:
            log("  %s missing, cannot skip" % SYMBOL_CSV)
            return 1
    else:
        master = build_symbol_master()
    report_coverage(master)

    if args.skip_symbols:
        log("\nSTEP 2 skipped by flag.")
        return 0

    if args.symbols:
        symbols = [s.strip().upper().replace(YAHOO_SUFFIX, "")
                   for s in args.symbols.split(",") if s.strip()]
    elif args.limit > 0:
        symbols = sorted(master)[: args.limit]
    else:
        symbols = list(DEFAULT_SYMBOLS)

    log("\n" + "=" * 70)
    log("STEP 2  Yahoo Finance OHLCV + Adj Close  (%s .. %s)"
        % (args.start, args.end or "now"))
    log("=" * 70)

    frames = []
    for symbol in symbols:
        frame = fetch_yahoo(symbol, args.start, args.end)
        if frame is not None:
            frames.append(frame)
        time.sleep(1.0)

    if not frames:
        log("\nNo Yahoo data retrieved, nothing written.")
        return 1

    combined = pd.concat(frames)
    os.makedirs(DATA_DIR, exist_ok=True)
    combined.reset_index().to_csv(YAHOO_CSV, index=False)
    log("\n  wrote %s  (%d rows, %d symbols)"
        % (YAHOO_CSV, len(combined), combined["Symbol"].nunique()))

    log("\n" + "=" * 70)
    log("STEP 3  compare Yahoo against the corpus")
    log("=" * 70)
    checks = []
    for frame in frames:
        symbol = frame["Symbol"].iloc[0]
        checks.append(compare(symbol, frame, args.price_tol, args.ratio_tol))
        time.sleep(0.5)

    checks = [c for c in checks if not c.empty]
    if checks:
        merged = pd.concat(checks)
        merged.to_csv(CHECK_CSV, index=False)
        log("\n  wrote %s  (%d compared rows)" % (CHECK_CSV, len(merged)))
        log("\n  price columns outside tolerance: %d"
            % int((merged["rel_Close"] > args.price_tol).sum()))
        log("  adj ratio outside tolerance    : %d"
            % int((merged["adj_ratio_delta"].abs() > args.ratio_tol).sum()))
    else:
        log("\n  no overlapping dates with the corpus, comparison skipped")

    return 0


if __name__ == "__main__":
    sys.exit(main())