# NEA Market Analysis Tool

A Python desktop app for exploring stock prices. Build a personal portfolio, inspect historical prices on a candlestick chart, and overlay a 30-step forecast to see how a simple model extends the latest closing price.

Built by **Mandar Shringari** for the A-Level Computer Science NEA.

## Try it locally

Use Python 3.12 with Tkinter installed. From the repository root, create a virtual environment called `.venv`. The existing `venv/` directory holds the application source.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install yfinance pandas numpy matplotlib scikit-learn
python venv/GUI.py
```

On Windows PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1`. The app creates its SQLite database on first launch and needs an internet connection to download prices from Yahoo Finance.

## Explore a stock

1. Create a local account and sign in.
2. Add a ticker such as `AAPL` to your portfolio to retrieve its price history.
3. Open the chart and compare the historical candles with the forecast. Each candle shows the opening, high, low, and closing prices for its period.

## How the forecast works

The model pairs each observed closing price with the preceding close and fits a linear regression. Starting from the latest close, it feeds each prediction back into the model to produce the next one. This makes the forecast easy to inspect and also means an early prediction error can carry through the rest of the series.

## Explore the source

- [Desktop interface](venv/GUI.py) — account, portfolio, and chart screens.
- [Data retrieval](venv/data_retrival.py) and [database schema](venv/database.py) — how prices reach local storage.
- [Regression model](venv/regression.py) and [chart rendering](venv/data_plotting.py) — how stored prices become a forecast and a candlestick chart.
