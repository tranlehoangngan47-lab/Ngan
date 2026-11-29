"""Download daily OHLCV for the 30 research tickers through 2026-06-30.

Install vnstock first (see README.md). Each ticker is saved separately so a
partial run can be resumed without downloading completed tickers again.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

if Path(".deps").exists():
    sys.path.insert(0, str(Path(".deps").resolve()))

import pandas as pd
import vnstock
from vnstock import Market


TICKERS = (
    "ACB", "BID", "BSR", "BVH", "CTG", "FPT", "GAS", "GVR", "HDB", "HPG",
    "MBB", "MSN", "MWG", "PLX", "POW", "SAB", "SSB", "SSI", "STB", "TCB",
    "TPB", "VCB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VPL", "VRE",
)
START = "2020-01-01"
END = "2026-06-30"
SOURCE = "vci"
RAW_DIR = Path("data/raw")
OUTPUT = Path("data/prices_daily.csv")
COVERAGE = Path("data/coverage.csv")


def clean(frame: pd.DataFrame, ticker: str) -> pd.DataFrame:
    required = {"time", "open", "high", "low", "close", "volume"}
    if not required.issubset(frame.columns):
        raise ValueError(f"{ticker}: missing columns {required - set(frame.columns)}")
    result = frame.loc[:, ["time", "open", "high", "low", "close", "volume"]].copy()
    result["date"] = pd.to_datetime(result.pop("time"), utc=True).dt.tz_convert(
        "Asia/Ho_Chi_Minh"
    ).dt.strftime("%Y-%m-%d")
    result.insert(0, "ticker", ticker)
    result.insert(2, "source", SOURCE)
    result = result.loc[(result.date >= START) & (result.date <= END)]
    for column in ("open", "high", "low", "close", "volume"):
        result[column] = pd.to_numeric(result[column], errors="coerce")
    result = result.drop_duplicates(["ticker", "date"]).sort_values("date")
    if result.empty or result[list(("open", "high", "low", "close", "volume"))].isna().any().any():
        raise ValueError(f"{ticker}: empty or incomplete OHLCV")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="download existing symbols again")
    args = parser.parse_args()
    api_key = os.environ.get("VNSTOCK_API_KEY")
    if api_key:
        vnstock.login(api_key)
    if vnstock.status()["tier"] == "guest":
        raise SystemExit(
            "Vnstock guest access returns only 365 days. Set VNSTOCK_API_KEY "
            "(free Community key for personal research) before downloading."
        )
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    errors: list[tuple[str, str]] = []
    for ticker in TICKERS:
        path = RAW_DIR / f"{ticker}.csv"
        if path.exists() and not args.refresh:
            cached = pd.read_csv(path)
            if not cached.empty and cached.date.min() <= "2025-05-13" and cached.date.max() >= END:
                print(f"{ticker}: cached", flush=True)
                continue
        try:
            frame = Market().equity(ticker).ohlcv(
                start=START, end=END, interval="1D", source=SOURCE
            )
            result = clean(frame, ticker)
            result.to_csv(path, index=False, encoding="utf-8-sig")
            print(f"{ticker}: {len(result)} rows, {result.date.min()} to {result.date.max()}", flush=True)
        except Exception as exc:
            errors.append((ticker, str(exc)))
            print(f"{ticker}: ERROR {exc}", flush=True)
        time.sleep(2)

    frames = [pd.read_csv(RAW_DIR / f"{t}.csv") for t in TICKERS if (RAW_DIR / f"{t}.csv").exists()]
    if frames:
        combined = pd.concat(frames, ignore_index=True).sort_values(["ticker", "date"])
        combined.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
        coverage = combined.groupby("ticker").agg(
            rows=("date", "size"), first_date=("date", "min"), last_date=("date", "max")
        ).reset_index()
        coverage.to_csv(COVERAGE, index=False, encoding="utf-8-sig")
        print(f"Saved {len(combined)} rows for {len(coverage)} tickers", flush=True)
    if errors:
        raise SystemExit(f"Failed: {', '.join(t for t, _ in errors)}")


if __name__ == "__main__":
    main()
