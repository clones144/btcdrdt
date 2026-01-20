#!/usr/bin/env python3

import sys
import requests
from datetime import datetime, timezone, timedelta

# ---- Configuration ----
COIN_ID = "bitcoin"
VS_CURRENCY = "usd"
DELTA_SECONDS = 60  # time window on each side (±60s)

def parse_utc(ts):
    """
    Accepts:
      - ISO 8601: 2026-01-20T18:00:00Z
      - Unix seconds
    Returns Unix timestamp (int)
    """
    try:
        return int(ts)
    except ValueError:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return int(dt.timestamp())

def fetch_price(timestamp):
    """
    Fetch BTC price at a specific Unix timestamp using CoinGecko
    """
    url = f"https://api.coingecko.com/api/v3/coins/{COIN_ID}/market_chart/range"
    params = {
        "vs_currency": VS_CURRENCY,
        "from": timestamp - 1,
        "to": timestamp + 1
    }
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    prices = r.json()["prices"]
    if not prices:
        raise RuntimeError("No price data returned")
    return prices[0][1]

def main():
    if len(sys.argv) != 2:
        print("Usage: btcdrdt.py <UTC time>")
        print("Example:")
        print("  btcdrdt.py 2026-01-20T18:00:00Z")
        sys.exit(1)

    t0 = parse_utc(sys.argv[1])
    t_minus = t0 - DELTA_SECONDS
    t_plus = t0 + DELTA_SECONDS

    p_minus = fetch_price(t_minus)
    p_plus = fetch_price(t_plus)

    derivative = (p_plus - p_minus) / (2 * DELTA_SECONDS)

    print(f"UTC time: {datetime.fromtimestamp(t0, timezone.utc).isoformat()}")
    print(f"BTC price derivative:")
    print(f"  d(BTC)/dt ≈ {derivative:.6f} USD/sec")
    print(f"  ≈ {derivative * 3600:.2f} USD/hour")

if __name__ == "__main__":
    main()

