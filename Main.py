import time, requests, pandas as pd, numpy as np
from flask import Flask
import threading

TELEGRAM_TOKEN = 9213212364:AAFJ-wH9e5ppMeP5lqajfcS8S5nGJ9adURc
CHAT_ID = "6389296707"

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot khdam!"
threading.Thread(target=lambda: app.run(host='0.0.0.0', port=8080), daemon=True).start()

def get_all_symbols():
    try:
        url = "https://fapi.binance.com/fapi/v1/ticker/24hr"
        data = requests.get(url, timeout=15).json()
        # غير USDT و ماشي BULL و BEAR
        coins = [d for d in data if d['symbol'].endswith('USDT') and 'BULL' not in d['symbol'] and 'BEAR' not in d['symbol']]
        # رتب على حسب الفوليم
        coins = sorted(coins, key=lambda x: float(x['quoteVolume']), reverse=True)
        # خود أقوى 100
        return [c['symbol'] for c in coins[:100]]
    except:
        return ["PHAROSUSDT","FIGHTUSDT","BTCUSDT","ETHUSDT","SOLUSDT"]

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, data={"chat_id": CHAT_ID, "text": msg}, timeout=10)
    except:
        pass

def get_klines(symbol):
    url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval=15m&limit=100"
    data = requests.get(url, timeout=10).json()
    df = pd.DataFrame(data, columns=["time","open","high","low","close","vol","ct","qa","nt","tb","tq","ig"])
    df["close"] = df["close"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)
    return df

def calc_cci(df, period=20):
    tp = (df["high"] + df["low"] + df["close"]) / 3
    sma = tp.rolling(period).mean()
    md = tp.rolling(period).apply(lambda x: np.mean(np.abs(x - np.mean(x))))
    return ((tp - sma) / (0.015 * md)).iloc[-1]

def calc_stochrsi(df, period=14):
    close = df["close"]
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = -delta.where(delta < 0, 0).rolling(period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    stoch = (rsi - rsi.rolling(period).min()) / (rsi.rolling(period).max() - rsi.rolling(period).min()) * 100
    return stoch.iloc[-1]

sent = set()
send_telegram("✅ البوت بدا خدام - كيقلب فـ 100 عملة!")
print("خدام...")

while True:
    SYMBOLS = get_all_symbols()
    print(f"كيقلب فـ {len(SYMBOLS)} عملة")
    for sym in SYMBOLS:
        try:
            df = get_klines(sym)
            cci = calc_cci(df)
            stoch = calc_stochrsi(df)
            if cci > 200 and stoch > 90 and sym+"_s" not in sent:
                send_telegram(f"🔴 شورت! {sym}\nCCI: {cci:.1f}\nSTOCHRSI: {stoch:.1f}\nفريم: 15m")
                sent.add(sym+"_s")
            if cci < -200 and stoch < 10 and sym+"_l" not in sent:
                send_telegram(f"🟢 لونغ! {sym}\nCCI: {cci:.1f}\nSTOCHRSI: {stoch:.1f}\nفريم: 15m")
                sent.add(sym+"_l")
            if -100 < cci < 100:
                sent.discard(sym+"_s")
                sent.discard(sym+"_l")
        except:
            continue
    time.sleep(300)