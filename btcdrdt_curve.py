#!/usr/bin/env python3

import sys
import requests
from datetime import datetime, timezone
import matplotlib.pyplot as plt

COIN_ID = "bitcoin"
VS_CURRENCY = "usd"

FETCH_PAD = 3600        # extra data on each side (seconds)
WINDOW = 1800           # regression window ± seconds
STEP = 300              # compute derivative every 5 minutes

def parse_utc(ts):
    try:
        return int(ts)
    except ValueError:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return int(dt.timestamp())

def fetch_prices(t_start, t_end):
    url = f"https://api.coingecko.com/api/v3/coins/{COIN_ID}/market_chart/range"
    params = {
        "vs_currency": VS_CURRENCY,
        "from": t_start,
        "to": t_end,
    }
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    return [(p[0] / 1000.0, p[1]) for p in r.json()["prices"]]

def slope(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    xm = sum(xs) / n
    ym = sum(ys) / n
    num = sum((x - xm) * (y - ym) for x, y in zip(xs, ys))
    den = sum((x - xm) ** 2 for x in xs)
    return num / den if den else None

def derivative_at(t0, data):
    xs, ys = [], []
    for t, p in data:
        if abs(t - t0) <= WINDOW:
            xs.append(t)
            ys.append(p)
    return slope(xs, ys)

def main():
    if len(sys.argv) != 3:
        print("Usage: btcdrdt_curve.py <UTC start> <UTC end>")
        sys.exit(1)

    t_start = parse_utc(sys.argv[1])
    t_end   = parse_utc(sys.argv[2])

    data = fetch_prices(t_start - FETCH_PAD, t_end + FETCH_PAD)

    times = []
    derivs = []

    t = t_start
    while t <= t_end:
        d = derivative_at(t, data)
        if d is not None:
            times.append(datetime.fromtimestamp(t, timezone.utc))
            derivs.append(d * 3600)  # USD/hour
        t += STEP

    plt.figure(figsize=(10, 5))
    plt.plot(times, derivs, linewidth=1.5)
    plt.axhline(0, linestyle="--", linewidth=0.8)
    plt.title("BTC Price Derivative (USD/hour)")
    plt.xlabel("UTC Time")
    plt.ylabel("USD / hour")
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    main()

