import os, math, time
from datetime import datetime, timezone
from typing import List, Dict, Any
import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

API_KEY = os.getenv("TWELVE_DATA_API_KEY", "").strip()
SYMBOL = os.getenv("SYMBOL", "EUR/USD")
BASE = "https://api.twelvedata.com"

app = FastAPI(title="Market Signal Trial")
app.mount("/static", StaticFiles(directory="static"), name="static")

def ema(values: List[float], period: int) -> List[float]:
    if len(values) < period:
        return []
    k = 2 / (period + 1)
    out = [sum(values[:period]) / period]
    for v in values[period:]:
        out.append(v * k + out[-1] * (1 - k))
    return [None] * (period - 1) + out

def rsi(values: List[float], period: int = 14):
    if len(values) <= period:
        return None
    gains, losses = [], []
    for i in range(1, len(values)):
        d = values[i] - values[i-1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    return 100 - (100 / (1 + avg_gain / avg_loss))

def get_candles():
    if not API_KEY:
        raise ValueError("API key সেট করা হয়নি। Render Environment-এ TWELVE_DATA_API_KEY যোগ করুন।")
    response = requests.get(
        f"{BASE}/time_series",
        params={"symbol": SYMBOL, "interval": "1min", "outputsize": 100,
                "apikey": API_KEY, "format": "JSON"},
        timeout=20
    )
    response.raise_for_status()
    data = response.json()
    if "values" not in data:
        raise ValueError(data.get("message", "ডেটা পাওয়া যায়নি; API key বা quota পরীক্ষা করুন।"))
    rows = list(reversed(data["values"]))
    closes = [float(x["close"]) for x in rows]
    return rows, closes

@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()

@app.get("/api/signal")
def signal():
    try:
        rows, closes = get_candles()
        e9, e21 = ema(closes, 9), ema(closes, 21)
        rv = rsi(closes, 14)
        if not e9 or not e21 or rv is None:
            raise ValueError("পর্যাপ্ত ক্যান্ডেল নেই।")
        # MACD = EMA12 - EMA26; signal line = EMA9 of MACD series
        e12, e26 = ema(closes, 12), ema(closes, 26)
        macd_series = [a-b for a,b in zip(e12, e26) if a is not None and b is not None]
        sig_series = ema(macd_series, 9)
        macd = macd_series[-1] if macd_series else 0
        macd_sig = sig_series[-1] if sig_series else 0
        score = 0
        score += 1 if e9[-1] > e21[-1] else -1
        score += 1 if rv > 52 else (-1 if rv < 48 else 0)
        score += 1 if macd > macd_sig else -1
        if score >= 2:
            direction = "UP"
        elif score <= -2:
            direction = "DOWN"
        else:
            direction = "WAIT"
        confidence = round(abs(score) / 3 * 100)
        return {
            "symbol": SYMBOL, "interval": "1 minute",
            "signal": direction, "confidence_score": confidence,
            "rsi14": round(rv, 2), "ema9": round(e9[-1], 6),
            "ema21": round(e21[-1], 6), "macd": round(macd, 7),
            "macd_signal": round(macd_sig, 7),
            "last_close": closes[-1], "candle_time": rows[-1]["datetime"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "source": "Twelve Data (not Quotex OTC quotes)",
            "notice": "এটি পরীক্ষামূলক টেকনিক্যাল সিগন্যাল; জয়ের সম্ভাবনা বা লাভের নিশ্চয়তা নয়।"
        }
    except Exception as e:
        return {"signal": "WAIT", "error": str(e),
                "notice": "ডেটা না থাকলে কোনো ট্রেড সিদ্ধান্ত নেবেন না।"}
