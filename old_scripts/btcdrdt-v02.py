#!/usr/bin/env python3

import sys
import requests
from datetime import datetime, timezone

COIN_ID = "bitcoin"
VS_CURRENCY = "usd"
WINDOW_SECONDS = 300      # ±5 minutes
DERIV_WINDOW = 60         # central difference ±60s

def parse_utc(ts):
    try:
        return int(ts)
    except ValueError:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return int(dt.timestamp())
        except Exception as e:
            raise ValueError(f"Invalid UTC time format: {ts}") from e

def fetch_prices(t0):
    url = f"https://api.coingecko.com/api/v3/coins/{COIN_ID}/market_chart/range"
    params = {
        "vs_currency": VS_CURRENCY,
        "from": t0 - WINDOW_SECONDS,
        "to": t0 + WINDOW_SECONDS,
    }
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    return r.json()["prices"]

def nearest_price(prices, target_ts):
    return min(prices, key=lambda p: abs(p[0]/1000 - target_ts))[1]

def main():
    if len(sys.argv) != 2:
        print("Usage: btcdrdt.py <UTC time>")
        sys.exit(1)

    t0 = parse_utc(sys.argv[1])
    prices = fetch_prices(t0)

    if len(prices) < 2:
        raise RuntimeError("Insufficient price data returned")

    p_minus = nearest_price(prices, t0 - DERIV_WINDOW)
    p_plus  = nearest_price(prices, t0 + DERIV_WINDOW)

    derivative = (p_plus - p_minus) / (2 * DERIV_WINDOW)

    print(f"UTC time: {datetime.fromtimestamp(t0, timezone.utc).isoformat()}")
    print(f"d(BTC)/dt ≈ {derivative:.6f} USD/sec")
    print(f"≈ {derivative * 3600:.2f} USD/hour")

if __name__ == "__main__":
    main()

