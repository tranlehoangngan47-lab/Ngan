"""Download the user-selected stocks from EasyStock's public download data.

The source page is https://easystock.vn/easystock-download.html. The page's
download button reads each symbol's public JSON file from /stock-data/.
This script keeps only 2020-01-01 through 2026-06-30 and records coverage.
"""

from __future__ import annotations

import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


TICKERS = (
    "ACB", "BID", "BSR", "BVH", "CTG", "FPT", "GAS", "GVR", "HDB", "HPG",
    "MBB", "MSN", "MWG", "PLX", "POW", "SAB", "SSB", "SSI", "STB", "TCB",
    "TPB", "VCB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VPL", "VRE",
)
START = "2020-01-01"
END = "2026-06-30"
BASE_URL = "https://easystock.vn/stock-data/"
DATA_DIR = Path("data")
OUT = DATA_DIR / "prices_daily.csv"
COVERAGE = DATA_DIR / "coverage.csv"
FIELDS = ("ticker", "date", "open", "high", "low", "close", "volume", "source")


def download(ticker: str) -> list[dict]:
    request = urllib.request.Request(
        BASE_URL + ticker + ".json",
        headers={"User-Agent": "Ngan academic research data download"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        bars = json.load(response)
    if not isinstance(bars, list):
        raise ValueError("Expected a list of OHLCV records")
    return bars


def standardize(ticker: str, bars: list[dict]) -> list[dict]:
    rows = []
    seen = set()
    for bar in bars:
        date = bar["time"][:10]
        if not START <= date <= END:
            continue
        if date in seen:
            raise ValueError(f"Duplicate date: {ticker} {date}")
        seen.add(date)
        row = {
            "ticker": ticker,
            "date": date,
            "open": float(bar["open"]),
            "high": float(bar["high"]),
            "low": float(bar["low"]),
            "close": float(bar["close"]),
            "volume": int(bar["volume"]),
            "source": "EasyStock",
        }
        if min(row[k] for k in ("open", "high", "low", "close")) <= 0 or row["volume"] < 0:
            raise ValueError(f"Invalid price/volume: {ticker} {date}")
        rows.append(row)
    return sorted(rows, key=lambda row: row["date"])


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    all_rows = []
    coverage = []
    problems = []
    for ticker in TICKERS:
        try:
            rows = standardize(ticker, download(ticker))
            if not rows:
                raise ValueError("No rows in requested date range")
            all_rows.extend(rows)
            bad_ohlc = sum(
                row["high"] + 0.01 < max(row["open"], row["close"], row["low"])
                or row["low"] - 0.01 > min(row["open"], row["close"], row["high"])
                for row in rows
            )
            coverage.append({
                "ticker": ticker,
                "rows": len(rows),
                "first_date": rows[0]["date"],
                "last_date": rows[-1]["date"],
                "ohlc_anomalies": bad_ohlc,
            })
            print(f"{ticker}: {len(rows)} rows, {rows[0]['date']}–{rows[-1]['date']}, anomalies={bad_ohlc}", flush=True)
        except Exception as exc:
            problems.append(f"{ticker}: {exc}")
            print(f"{ticker}: ERROR {exc}", flush=True)
        time.sleep(2)
    if problems or len(coverage) != len(TICKERS):
        raise SystemExit("Download incomplete: " + "; ".join(problems))
    with OUT.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(all_rows)
    with COVERAGE.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=coverage[0].keys())
        writer.writeheader()
        writer.writerows(coverage)
    (DATA_DIR / "provenance.json").write_text(json.dumps({
        "source_page": "https://easystock.vn/easystock-download.html",
        "source_files": BASE_URL + "{ticker}.json",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "date_start": START,
        "date_end": END,
        "price_unit": "thousand VND, per source page",
        "volume_unit": "shares, per source page",
        "tickers": list(TICKERS),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(all_rows)} rows from {len(coverage)} tickers to {OUT}")


if __name__ == "__main__":
    main()
