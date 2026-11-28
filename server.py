
from flask import Flask, jsonify, request
from flask_cors import CORS
import yfinance as yf
import pandas as pd
import numpy as np

app = Flask(__name__)
CORS(app)

SYMBOL = "GC=F"


def get_signal(timeframe):
    interval = "1m" if timeframe == 1 else "5m"

    try:
        data = yf.download(
            SYMBOL,
            period="1d",
            interval=interval,
            progress=False
        )

        if data.empty or len(data) < 30:
            raise Exception("Narx ma'lumotlari yetarli emas")

        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        close = data["Close"].dropna()

        ema9 = close.ewm(span=9).mean()
        ema21 = close.ewm(span=21).mean()

        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = -delta.clip(upper=0).rolling(14).mean()

        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))

        middle = close.rolling(20).mean()
        std = close.rolling(20).std()
        upper = middle + 2 * std
        lower = middle - 2 * std

        price = float(close.iloc[-1])
        e9 = float(ema9.iloc[-1])
        e21 = float(ema21.iloc[-1])
        r = float(rsi.iloc[-1])

        signal = "WAIT"
        trend = "SIDEWAYS"
        strength = 0

        if e9 > e21:
            trend = "BULLISH"
            strength = 65
            if 50 < r < 70:
                signal = "BUY"

        elif e9 < e21:
            trend = "BEARISH"
            strength = 65
            if 30 < r < 50:
                signal = "SELL"

        sl = None
        tp = None
        entry = None

        if signal == "BUY":
            entry = round(price, 2)
            sl = round(price - 2, 2)
            tp = round(price + 4, 2)

        elif signal == "SELL":
            entry = round(price, 2)
            sl = round(price + 2, 2)
            tp = round(price - 4, 2)

        return {
            "online": True,
            "symbol": "XAUUSD",
            "price": round(price, 2),
            "change": round(
                float(close.pct_change().iloc[-1] * 100), 3
            ),
            "signal": signal,
            "trend": trend,
            "strength": strength,
            "entry": entry,
            "sl": sl,
            "tp": tp,
            "ema9": round(e9, 2),
            "ema21": round(e21, 2),
            "rsi": round(r, 2),
            "bb": round(float(upper.iloc[-1]), 2)
        }

    except Exception as e:
        return {
            "online": False,
            "signal": "WAIT",
            "trend": str(e)
        }


@app.route("/")
def home():
    return "GoldScalperPro API is running!"


@app.route("/signal")
def signal():
    timeframe = request.args.get("timeframe", "1")

    if timeframe not in ["1", "5"]:
        return jsonify({"error": "Use M1 or M5"}), 400

    return jsonify(get_signal(int(timeframe)))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
