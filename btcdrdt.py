#!/usr/bin/env python3

import sys
import requests
from datetime import datetime, timezone

COIN_ID = "bitcoin"
VS_CURRENCY = "usd"

# How much data to pull around the target time
WINDOW_SECONDS = 1800  # ±30 minutes

def parse_utc(ts: str) -> int:
    """Parse ISO8601 Z time or unix seconds into unix seconds (UTC)."""
    try:
        return int(ts)
    except ValueError:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return int(dt.timestamp())
        except Exception as e:
            raise ValueError(f"Invalid UTC time: {ts}") from e

def fetch_prices(t0: int):
    """Return list of [ms_timestamp, price] from CoinGecko."""
    url = f"https://api.coingecko.com/api/v3/coins/{COIN_ID}/market_chart/range"
    params = {
        "vs_currency": VS_CURRENCY,
        "from": t0 - WINDOW_SECONDS,
        "to": t0 + WINDOW_SECONDS,
    }
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    return data.get("prices", [])

def linear_regression_slope(xs, ys):
    """
    Least-squares slope of y = a + b*x.
    Returns b (units: y per x).
    """
    n = len(xs)
    if n < 2:
        raise RuntimeError("Need at least 2 points to compute slope")

    x_mean = sum(xs) / n
    y_mean = sum(ys) / n

    num = 0.0
    den = 0.0
    for x, y in zip(xs, ys):
        dx = x - x_mean
        num += dx * (y - y_mean)
        den += dx * dx

    if den == 0.0:
        raise RuntimeError("All timestamps identical; cannot compute slope")

    return num / den

def median(values):
    s = sorted(values)
    n = len(s)
    if n == 0:
        return None
    mid = n // 2
    return s[mid] if n % 2 == 1 else 0.5 * (s[mid - 1] + s[mid])

def main():
    if len(sys.argv) != 2:
        print("Usage: btcdrdt.py <UTC time>")
        print("Example: btcdrdt.py 2026-01-20T14:00:00Z")
        sys.exit(1)

    t0 = parse_utc(sys.argv[1])
    raw = fetch_prices(t0)

    if len(raw) < 2:
        raise RuntimeError("No (or insufficient) price data returned from API")

    # Convert ms -> seconds and keep only points inside the window (should already be)
    ts = [p[0] / 1000.0 for p in raw]
    ps = [p[1] for p in raw]

    # Diagnostics about sampling
    span = ts[-1] - ts[0]
    spacings = [ts[i+1] - ts[i] for i in range(len(ts)-1) if ts[i+1] > ts[i]]
    med_dt = median(spacings)

    # Fit slope in USD/sec
    slope = linear_regression_slope(ts, ps)

    print(f"UTC time: {datetime.fromtimestamp(t0, timezone.utc).isoformat()}")
    print(f"Points: {len(ts)} | span: {span:.0f}s | median dt: {med_dt:.1f}s" if med_dt else f"Points: {len(ts)}")
    print(f"d(BTC)/dt ≈ {slope:.6f} USD/sec")
    print(f"≈ {slope * 3600:.2f} USD/hour")

if __name__ == "__main__":
    main()

