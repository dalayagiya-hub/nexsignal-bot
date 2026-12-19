import os, json, urllib.request, time, datetime

TOKEN = os.environ.get("BOT_TOKEN", "")
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE"]
CHANNEL = "@NEXISIGNAL"
LEVERAGE = 10
STATE_FILE = "signals.json"

def tg(method, data):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req, timeout=30))

def binance(path):
    req = urllib.request.Request(
        f"https://api.binance.com{path}",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    return json.load(urllib.request.urlopen(req, timeout=30))

def klines(sym):
    data = binance(f"/api/v3/klines?symbol={sym}USDT&interval=1h&limit=50")
    return [float(x[4]) for x in data]

def price(sym):
    data = binance(f"/api/v3/ticker/price?symbol={sym}USDT")
    return float(data["price"])

def fmt(p):
    if p >= 10:
        return f"${p:,.2f}"
    if p >= 1:
        return f"${p:,.4f}"
    return f"${p:,.5f}"

def signal_data(sym):
    closes = klines(sym)
    entry = closes[-1]
    ma = sum(closes[-20:]) / 20
    direction = "LONG" if entry > ma else "SHORT"
    if direction == "LONG":
        tp = entry * 1.04
        sl = entry * 0.98
    else:
        tp = entry * 0.96
        sl = entry * 1.02
    return {
        "sym": sym,
        "entry": entry,
        "direction": direction,
        "tp": tp,
        "sl": sl,
        "leverage": LEVERAGE,
        "notified": [],
        "done": False,
    }

def format_signal(s):
    emoji = "🟢" if s["direction"] == "LONG" else "🔴"
    return (
        f"🔥 {s['sym']}USDT 🔥\n"
        f"━━━━━━━━━━\n"
        f"{s['direction']} {emoji}\n"
        f"💰 Entry: {fmt(s['entry'])}\n"
        f"🎯 TP: {fmt(s['tp'])}\n"
        f"🛑 SL: {fmt(s['sl'])}\n"
        f"⚡ Leverage: {s['leverage']}x\n"
        f"━━━━━━━━━━"
    )

def signal(sym):
    return format_signal(signal_data(sym))

def move_percent(s, current):
    if s["direction"] == "LONG":
        return (current - s["entry"]) / s["entry"] * 100
    return (s["entry"] - current) / s["entry"] * 100

def profit_percent(s, current):
    return move_percent(s, current) * s["leverage"]

def format_profit(s, current, kind):
    profit = profit_percent(s, current)
    sign = "+" if profit >= 0 else ""
    emoji = "🟢" if s["direction"] == "LONG" else "🔴"
    if kind == "tp":
        header = "🎯🎯 TP HIT 🎯🎯"
        footer = "🏆🏆🏆"
        label = "🏆 Profit"
    elif kind == "sl":
        header = "🛑🛑 SL HIT 🛑🛑"
        footer = "⚠️⚠️⚠️"
        label = "📉 Loss"
    else:
        header = "✅✅ PROFIT UPDATE ✅✅"
        footer = "💸💸💸"
        label = "🚀 Profit"
    return (
        f"{header}\n"
        f"━━━━━━━━━━━━\n"
        f"🔥 {s['sym']}USDT 🔥\n"
        f"{emoji} {s['direction']} {emoji}\n"
        f"━━━━━━━━━━━━\n"
        f"💰 Entry: {fmt(s['entry'])}\n"
        f"📍 Now: {fmt(current)}\n"
        f"{label}: {sign}{profit:.0f}% ({s['leverage']}x)\n"
        f"{footer}\n"
        f"━━━━━━━━━━━━"
    )

def save_state(active):
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(active, f)
    except Exception:
        pass

def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return []

def post_daily(active):
    signals = [signal_data(sym) for sym in COINS]
    text = "📊 Daily Signals\n\n" + "\n\n".join(format_signal(s) for s in signals)
    tg("sendMessage", {"chat_id": CHANNEL, "text": text})
    active[:] = signals
    save_state(active)
    return signals

def check_profit(active):
    changed = False
    for s in active:
        if s.get("done"):
            continue
        try:
            current = price(s["sym"])
        except Exception:
            continue
        move = move_percent(s, current)
        # Stop loss is a 2% price move against the signal.
        if move <= -2:
            try:
                tg("sendMessage", {
                    "chat_id": CHANNEL,
                    "text": format_profit(s, current, "sl"),
                })
            except Exception:
                pass
            s["done"] = True
            changed = True
            continue
        # Take profit is a 4% price move in favour of the signal.
        if move >= 4:
            try:
                tg("sendMessage", {
                    "chat_id": CHANNEL,
                    "text": format_profit(s, current, "tp"),
                })
            except Exception:
                pass
            s["done"] = True
            changed = True
            continue
        # Profit updates at each 1% price move: +10%, +20%, +30% at 10x.
        milestone = int(move)
        if milestone >= 1 and milestone not in s.get("notified", []):
            try:
                tg("sendMessage", {
                    "chat_id": CHANNEL,
                    "text": format_profit(s, current, "profit"),
                })
            except Exception:
                pass
            s.setdefault("notified", []).extend(
                [m for m in range(1, milestone + 1) if m not in s["notified"]]
            )
            changed = True
    if changed:
        save_state(active)

def profit_text(active):
    if not active:
        return "Signal na bn, /post gahanna."
    lines = ["📊 Profit Now", "━━━━━━━━━━"]
    for s in active:
        try:
            current = price(s["sym"])
            profit = profit_percent(s, current)
            sign = "+" if profit >= 0 else ""
            lines.append(
                f"{s['sym']}USDT {s['direction']}: {sign}{profit:.0f}% ({s['leverage']}x)"
            )
        except Exception:
            lines.append(f"{s['sym']}USDT {s['direction']}: balanna ba")
    lines.append("━━━━━━━━━━")
    return "\n".join(lines)

def main():
    active = load_state()
    last_post_date = ""
    last_check = 0
    offset = 0
    while True:
        now = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=5, minutes=30))
        )
        if now.hour == 18 and now.minute == 0 and last_post_date != str(now.date()):
            last_post_date = str(now.date())
            try:
                post_daily(active)
            except Exception:
                pass
        if time.time() - last_check >= 60:
            last_check = time.time()
            try:
                check_profit(active)
            except Exception:
                pass
        try:
            updates = tg("getUpdates", {"offset": offset, "timeout": 25}).get("result", [])
        except Exception:
            time.sleep(5)
            continue
        for u in updates:
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            text = msg.get("text", "")
            chat = msg.get("chat", {}).get("id")
            try:
                if text.startswith("/start") and chat:
                    tg("sendMessage", {
                        "chat_id": chat,
                        "text": "📈 NexSignal\n\nChoose coin:",
                        "reply_markup": {"inline_keyboard": [
                            [{"text": "BTC", "callback_data": "BTC"},
                             {"text": "ETH", "callback_data": "ETH"}],
                            [{"text": "SOL", "callback_data": "SOL"},
                             {"text": "XRP", "callback_data": "XRP"}],
                        ]},
                    })
                elif text.startswith("/post"):
                    post_daily(active)
                elif text.startswith("/profit") and chat:
                    tg("sendMessage", {"chat_id": chat, "text": profit_text(active)})
                elif text.startswith("/signal") and chat:
                    tg("sendMessage", {
                        "chat_id": chat,
                        "text": "\n\n".join(signal(sym) for sym in COINS),
                    })
                cb = u.get("callback_query")
                if cb:
                    tg("sendMessage", {
                        "chat_id": cb["message"]["chat"]["id"],
                        "text": signal(cb["data"]),
                    })
            except Exception:
                pass

if __name__ == "__main__":
    main()
