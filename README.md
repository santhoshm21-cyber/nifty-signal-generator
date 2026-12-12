# NIFTY Options Signal Generator — Version 1.0

A mobile-friendly Streamlit dashboard that generates directional NIFTY signals:
- BUY CE
- BUY PE
- NO TRADE

It does **not** connect to a broker, place orders, or claim to provide guaranteed/profitable signals.

## 1. Requirements
- Python 3.10 or newer
- Internet connection
- A computer for initial installation (dashboard can then be opened on your phone using the same Wi-Fi network)

## 2. Install

### Windows
```bash
cd nifty_signal_generator
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

### macOS / Linux
```bash
cd nifty_signal_generator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Streamlit prints a local URL, normally http://localhost:8501.

## 3. Open on your phone
For phone access on the same Wi-Fi:
1. Find your computer's local IP address.
2. Run:
```bash
streamlit run app.py --server.address 0.0.0.0
```
3. On your phone, open `http://COMPUTER_LOCAL_IP:8501`.
Do not expose the dashboard directly to the public internet without authentication and secure hosting.

## 4. Data source and limitations
The prototype downloads NIFTY index candles from Yahoo Finance using `yfinance` and symbol `^NSEI`. Free public feeds can be delayed, throttled, incomplete or unavailable; they are not a substitute for a licensed exchange data feed. The dashboard displays the last candle timestamp and approximate age.

Yahoo Finance may not consistently provide intraday history. If the feed fails, try later or use a licensed provider. Do not scrape NSE pages or bypass their access controls/terms.

## 5. Signal rules
A score is calculated from five directional checks.

Bullish checks:
- EMA 9 > EMA 21
- Close > intraday VWAP
- RSI(14) > 55
- Volume > 20-candle average
- Close > previous candle high

Bearish checks:
- EMA 9 < EMA 21
- Close < intraday VWAP
- RSI(14) < 45
- Volume > 20-candle average
- Close < previous candle low

The default minimum score is 4 out of 5. If neither side qualifies, the app displays NO TRADE. These are illustrative rules and have not been shown to be profitable.

## 6. Important options limitation
Version 1.0 produces a directional NIFTY signal only. It does not download a reliable live option chain and therefore does not select a strike/expiry or provide a live option premium. Do not convert a spot signal into an options order without independently checking:
- expiry and strike
- bid/ask spread and liquidity
- premium and implied volatility
- lot size and available capital
- slippage, brokerage, taxes and other charges

The displayed premium stop-loss/target settings are placeholders for a later option-premium module; they are not applied to a live contract.

## 7. Before any live use
- Verify timestamps and feed quality.
- Add robust logging and data validation.
- Backtest with realistic spreads, slippage, charges and expiry handling.
- Paper trade for several weeks.
- Define daily loss and position-size limits.
- Check current SEBI, exchange and data-provider requirements.
- Treat every signal as fallible. No return is guaranteed.

## 8. Project files
- `app.py` — dashboard and indicator/signal logic
- `requirements.txt` — Python dependencies
