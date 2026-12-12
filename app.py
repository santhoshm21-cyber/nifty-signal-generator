import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timezone

st.set_page_config(page_title="NIFTY Options Signal Generator", page_icon="📈", layout="wide")

st.title("📈 NIFTY Options Signal Generator")
st.caption("Research and paper-trading tool · No broker connection · No order execution")

with st.sidebar:
    st.header("Settings")
    symbol = st.text_input("Yahoo Finance symbol", value="^NSEI")
    interval = st.selectbox("Candle interval", ["5m", "15m", "1m"], index=0)
    period = st.selectbox("Lookback period", ["5d", "1mo"], index=0)
    min_score = st.slider("Minimum signal score", 3, 5, 4)
    sl_pct = st.slider("Illustrative option-premium stop loss (%)", 5, 50, 20) / 100
    target_pct = st.slider("Illustrative option-premium target (%)", 5, 100, 30) / 100
    st.caption("Premium risk levels are examples only. No option premium is fetched in this version.")
    refresh = st.button("Refresh market data", type="primary", use_container_width=True)

@st.cache_data(ttl=60, show_spinner=False)
def load_data(ticker, interval, period, cache_buster):
    obj = yf.Ticker(ticker)
    df = obj.history(period=period, interval=interval, auto_adjust=False)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.rename(columns={c: c.title() for c in df.columns})
    df.index = pd.to_datetime(df.index)
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    return df

def rsi(series, length=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/length, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/length, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def add_indicators(df):
    out = df.copy()
    out["EMA9"] = out["Close"].ewm(span=9, adjust=False).mean()
    out["EMA21"] = out["Close"].ewm(span=21, adjust=False).mean()
    typical = (out["High"] + out["Low"] + out["Close"]) / 3
    # Intraday VWAP resets each trading day.
    day = out.index.date
    vol = out["Volume"].fillna(0)
    pv = typical * vol
    out["VWAP"] = pv.groupby(day).cumsum() / vol.groupby(day).cumsum().replace(0, np.nan)
    out["RSI"] = rsi(out["Close"])
    out["VolMA20"] = out["Volume"].rolling(20).mean()
    out["VolumeOK"] = out["Volume"] > out["VolMA20"]
    return out

def make_signal(row, score_needed):
    if pd.isna(row["RSI"]) or pd.isna(row["VWAP"]) or pd.isna(row["VolMA20"]):
        return "INSUFFICIENT DATA", 0, ["Waiting for enough candles to calculate indicators."]
    bull = {
        "EMA9 above EMA21": row["EMA9"] > row["EMA21"],
        "Price above VWAP": row["Close"] > row["VWAP"],
        "RSI above 55": row["RSI"] > 55,
        "Volume above 20-candle average": bool(row["VolumeOK"]),
        "Price above previous candle high": row["Close"] > row.get("PrevHigh", np.inf),
    }
    bear = {
        "EMA9 below EMA21": row["EMA9"] < row["EMA21"],
        "Price below VWAP": row["Close"] < row["VWAP"],
        "RSI below 45": row["RSI"] < 45,
        "Volume above 20-candle average": bool(row["VolumeOK"]),
        "Price below previous candle low": row["Close"] < row.get("PrevLow", -np.inf),
    }
    bs, ps = sum(bull.values()), sum(bear.values())
    if bs >= score_needed and bs > ps:
        return "BUY CE", bs, [k for k, v in bull.items() if v]
    if ps >= score_needed and ps > bs:
        return "BUY PE", ps, [k for k, v in bear.items() if v]
    return "NO TRADE", max(bs, ps), ["Confirmation is incomplete; wait for a clearer setup."]

# Cache buster changes only when the refresh button is clicked.
cache_key = datetime.now().strftime("%Y%m%d%H%M%S") if refresh else "cached"
with st.spinner("Loading NIFTY candles..."):
    raw = load_data(symbol.strip(), interval, period, cache_key)

if raw.empty:
    st.error("Market data could not be loaded. Check your internet connection, symbol and Yahoo Finance availability. Try again later.")
    st.info("This app uses Yahoo Finance through yfinance as a low-cost prototype source. It is not an exchange-authorized real-time feed.")
    st.stop()

required = {"Open", "High", "Low", "Close", "Volume"}
if not required.issubset(raw.columns):
    st.error(f"Downloaded data is missing required columns: {sorted(required - set(raw.columns))}")
    st.stop()

data = add_indicators(raw.dropna(subset=["Close"]).copy())
data["PrevHigh"] = data["High"].shift(1)
data["PrevLow"] = data["Low"].shift(1)
last = data.iloc[-1]
signal, score, reasons = make_signal(last, min_score)

now_utc = datetime.now(timezone.utc)
last_ts = data.index[-1]
age_minutes = max(0, (now_utc - last_ts.to_pydatetime().astimezone(timezone.utc)).total_seconds()/60)
market_status = "Recent candle" if age_minutes < 20 else "Possibly delayed / stale"
st.caption(f"Data source: Yahoo Finance · Last candle: {last_ts.strftime('%Y-%m-%d %H:%M %Z')} · {market_status} · Approx. age: {age_minutes:.0f} min")

c1, c2, c3, c4 = st.columns(4)
c1.metric("NIFTY close", f"{last['Close']:,.2f}")
c2.metric("EMA 9", f"{last['EMA9']:,.2f}" if pd.notna(last["EMA9"]) else "—")
c3.metric("EMA 21", f"{last['EMA21']:,.2f}" if pd.notna(last["EMA21"]) else "—")
c4.metric("RSI (14)", f"{last['RSI']:.1f}" if pd.notna(last["RSI"]) else "—")

st.divider()
left, right = st.columns([1.15, 1])
with left:
    if signal == "BUY CE":
        st.success(f"## {signal}")
    elif signal == "BUY PE":
        st.error(f"## {signal}")
    else:
        st.warning(f"## {signal}")
    st.metric("Signal score", f"{score}/5")
    st.write("**Conditions met**")
    for item in reasons:
        st.write(f"✓ {item}")
    if signal.startswith("BUY"):
        st.info("Directional index signal only. Confirm the option contract, liquidity, spread and premium separately before considering any trade.")
    else:
        st.caption("No entry is suggested by the current rule set.")
with right:
    st.subheader("Indicator snapshot")
    st.write(f"**VWAP:** {last['VWAP']:,.2f}" if pd.notna(last["VWAP"]) else "**VWAP:** unavailable")
    st.write(f"**Volume:** {last['Volume']:,.0f}")
    st.write(f"**20-candle average volume:** {last['VolMA20']:,.0f}" if pd.notna(last["VolMA20"]) else "**20-candle average volume:** warming up")
    st.write(f"**Close vs VWAP:** {'Above' if last['Close'] > last['VWAP'] else 'Below' if pd.notna(last['VWAP']) else 'Unavailable'}")

st.subheader("NIFTY price and indicators")
chart_cols = ["Close", "EMA9", "EMA21", "VWAP"]
st.line_chart(data[chart_cols].tail(120), height=320)

st.subheader("Recent candles")
show_cols = ["Open", "High", "Low", "Close", "Volume", "EMA9", "EMA21", "VWAP", "RSI"]
st.dataframe(data[show_cols].tail(20).sort_index(ascending=False), use_container_width=True)

st.subheader("Option contract details")
st.warning("Version 1.0 does not fetch NIFTY option-chain quotes. It therefore does not recommend a strike, expiry, entry premium, or live premium stop/target. Do not treat the index signal as a complete options trade.")
uploaded = st.file_uploader("Optional: upload an option-chain CSV for your own review (not yet used to create signals)", type=["csv"])
if uploaded is not None:
    try:
        oc = pd.read_csv(uploaded)
        st.dataframe(oc.head(30), use_container_width=True)
        st.caption("CSV displayed for inspection only; no option-chain rules are applied in this version.")
    except Exception as e:
        st.error(f"Could not read CSV: {e}")

st.caption("Educational software, not investment advice. Signals are unvalidated examples. Historical backtesting and paper trading are required. Market data may be delayed, missing, adjusted or incorrect. Never rely on this dashboard alone for a live trade.")
