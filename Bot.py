import os, json, urllib.request, time, datetime

TOKEN = os.environ.get("BOT_TOKEN", "")
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE"]
CHANNEL = "@NEXISIGNAL"
LEVERAGE = 10
STATE_FILE = "signals.json"
VIP_FILE = "vip_state.json"
ADMIN_ID = 8274119708
VIP_PRICE = 10
VIP_LIFETIME_PRICE = 99
VIP_6MONTH_PRICE = 30
BYBIT_UID = "557016704"
USDT_TRC20 = "TKKTYdtDwEZMUy5U9V34xmkfNVxUS9LQze"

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

def load_vip():
    try:
        with open(VIP_FILE) as f:
            return json.load(f)
    except Exception:
        return {"chat_id": None, "members": []}

VIP = load_vip()

def save_vip():
    try:
        with open(VIP_FILE, "w") as f:
            json.dump(VIP, f)
    except Exception:
        pass

def send_channels(text):
    chats = [VIP["chat_id"]] if VIP.get("chat_id") else [CHANNEL]
    for chat_id in chats:
        try:
            tg("sendMessage", {"chat_id": chat_id, "text": text})
        except Exception:
            pass

def vip_text():
    return (
        "💎 NexSignal VIP 💎\n"
        "━━━━━━━━━━━━\n"
        "🔥 5 signals daily\n"
        "✅ Entry • TP • SL • Leverage\n"
        "━━━━━━━━━━━━\n"
        f"📅 Monthly: ${VIP_PRICE}/month\n"
        f"🔥 6 Months: ${VIP_6MONTH_PRICE}\n"
        f"♾️ Lifetime: ${VIP_LIFETIME_PRICE} one-time\n"
        "━━━━━━━━━━━━\n"
        "👇 Choose your plan:"
    )

def vip_keyboard():
    return {"inline_keyboard": [
        [{"text": f"📅 Monthly ${VIP_PRICE}", "callback_data": "plan:monthly"}],
        [{"text": f"🔥 6 Months ${VIP_6MONTH_PRICE}", "callback_data": "plan:6month"}],
        [{"text": f"♾️ Lifetime ${VIP_LIFETIME_PRICE}", "callback_data": "plan:lifetime"}],
    ]}

def plan_payment_text(plan):
    prices = {"monthly": VIP_PRICE, "6month": VIP_6MONTH_PRICE, "lifetime": VIP_LIFETIME_PRICE}
    names = {"monthly": "📅 Monthly", "6month": "🔥 6 Months", "lifetime": "♾️ Lifetime"}
    price = prices.get(plan, VIP_PRICE)
    name = names.get(plan, names["monthly"])
    return (
        f"{name} - ${price}\n"
        "━━━━━━━━━━━━\n"
        f"Pay Bybit UID: {BYBIT_UID}\n"
        f"Or USDT TRC20:\n{USDT_TRC20}\n"
        "━━━━━━━━━━━━\n"
        "📸 Send your payment screenshot here."
    )

def wallet_balance(user_id):
    return float(VIP.setdefault("wallets", {}).get(str(user_id), 0))

def wallet_text(user_id):
    return (
        "💰 Wallet\n"
        "━━━━━━━━━━━━\n"
        f"Balance: ${wallet_balance(user_id):.2f}\n"
        "━━━━━━━━━━━━\n"
        "👇 Top up amount:"
    )

def wallet_keyboard():
    return {"inline_keyboard": [
        [{"text": "Top Up $10", "callback_data": "topup:10"},
         {"text": "Top Up $30", "callback_data": "topup:30"}],
        [{"text": "Top Up $99", "callback_data": "topup:99"}],
    ]}

def topup_payment_text(amount):
    return (
        f"💰 Top Up ${amount}\n"
        "━━━━━━━━━━━━\n"
        f"Pay Bybit UID: {BYBIT_UID}\n"
        f"Or USDT TRC20:\n{USDT_TRC20}\n"
        "━━━━━━━━━━━━\n"
        "📸 Send your payment screenshot here."
    )

def approve_vip(user_id, plan="monthly"):
    if not VIP.get("chat_id"):
        return False
    invite = tg("createChatInviteLink", {
        "chat_id": VIP["chat_id"],
        "member_limit": 1,
        "expire_date": int(time.time()) + 7 * 24 * 3600,
        "name": f"VIP {user_id}",
    })
    link = invite["result"]["invite_link"]
    now = int(time.time())
    member = None
    for m in VIP.setdefault("members", []):
        if m["user_id"] == user_id:
            member = m
            break
    if member is None:
        member = {"user_id": user_id, "expiry": now, "warned": False}
        VIP["members"].append(member)
    if plan == "lifetime":
        member["expiry"] = now + 100 * 365 * 24 * 3600
    elif plan == "6month":
        member["expiry"] = max(now, member.get("expiry", now)) + 180 * 24 * 3600
    else:
        member["expiry"] = max(now, member.get("expiry", now)) + 30 * 24 * 3600
    member["warned"] = False
    save_vip()
    tg("sendMessage", {
        "chat_id": user_id,
        "text": (
            f"✅ Payment approved!\n\n💎 VIP join link:\n{link}\n\n"
            + (
                "♾️ Valid: Lifetime" if plan == "lifetime"
                else "⏰ Valid: 6 months" if plan == "6month"
                else "⏰ Valid: 30 days"
            )
        ),
    })
    return True

def check_vip_expiry():
    if not VIP.get("chat_id"):
        return
    now = int(time.time())
    changed = False
    for m in list(VIP.get("members", [])):
        expiry = m.get("expiry", 0)
        if expiry <= now:
            try:
                tg("banChatMember", {"chat_id": VIP["chat_id"], "user_id": m["user_id"]})
                tg("unbanChatMember", {
                    "chat_id": VIP["chat_id"],
                    "user_id": m["user_id"],
                    "only_if_banned": True,
                })
            except Exception:
                pass
            try:
                tg("sendMessage", {
                    "chat_id": m["user_id"],
                    "text": "⏰ Your VIP has expired. Send /vip to renew.",
                })
            except Exception:
                pass
            VIP["members"].remove(m)
            changed = True
        elif expiry - now <= 3 * 24 * 3600 and not m.get("warned"):
            try:
                tg("sendMessage", {
                    "chat_id": m["user_id"],
                    "text": "⏰ Your VIP expires in 3 days. Send /vip to renew.",
                })
            except Exception:
                pass
            m["warned"] = True
            changed = True
    if changed:
        save_vip()

def post_daily(active):
    signals = [signal_data(sym) for sym in COINS]
    text = "📊 Daily Signals\n\n" + "\n\n".join(format_signal(s) for s in signals)
    if VIP.get("chat_id"):
        tg("sendMessage", {"chat_id": VIP["chat_id"], "text": text})
    else:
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
                send_channels(format_profit(s, current, "sl"))
            except Exception:
                pass
            s["done"] = True
            changed = True
            continue
        # Take profit is a 4% price move in favour of the signal.
        if move >= 4:
            try:
                send_channels(format_profit(s, current, "tp"))
            except Exception:
                pass
            s["done"] = True
            changed = True
            continue
        # Profit updates at each 1% price move: +10%, +20%, +30% at 10x.
        milestone = int(move)
        if milestone >= 1 and milestone not in s.get("notified", []):
            try:
                send_channels(format_profit(s, current, "profit"))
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
        return "✅ Proof\n━━━━━━━━━━━━\nNo active signal yet.\nNext signals: 6:00 PM"
    lines = ["✅ Proof - Profit Now", "━━━━━━━━━━━━"]
    for s in active:
        try:
            current = price(s["sym"])
            profit = profit_percent(s, current)
            sign = "+" if profit >= 0 else ""
            emoji = "🟢" if profit >= 0 else "🔴"
            lines.append(
                f"{emoji} {s['sym']}USDT {s['direction']}: {sign}{profit:.0f}% ({s['leverage']}x)"
            )
        except Exception:
            lines.append(f"⚪ {s['sym']}USDT {s['direction']}: unavailable")
    lines.append("━━━━━━━━━━━━")
    lines.append("💎 Join VIP: /vip")
    return "\n".join(lines)

def profile_text(user_id):
    for m in VIP.get("members", []):
        if m["user_id"] == user_id:
            expiry = m.get("expiry", 0)
            if expiry - int(time.time()) > 10 * 365 * 24 * 3600:
                valid = "♾️ Lifetime"
            else:
                valid = datetime.datetime.fromtimestamp(
                    expiry,
                    datetime.timezone(datetime.timedelta(hours=5, minutes=30)),
                ).strftime("%Y-%m-%d")
            return (
                f"👤 Profile\n━━━━━━━━━━━━\n💎 VIP: Active\n⏰ Valid: {valid}\n"
                f"💰 Balance: ${wallet_balance(user_id):.2f}"
            )
    return (
        "👤 Profile\n━━━━━━━━━━━━\n💎 VIP: Not active yet\n"
        f"💰 Balance: ${wallet_balance(user_id):.2f}\nJoin: /vip"
    )

def main():
    try:
        tg("setMyDescription",{"description":"NexSignal VIP - Daily crypto trading signals for BTC, ETH, SOL, XRP and DOGE. LONG and SHORT signals with entry price, take profit, stop loss and leverage. Join VIP for 5 signals daily."}); tg("setMyShortDescription",{"short_description":"Daily BTC ETH SOL XRP DOGE crypto signals - entry, TP, SL, leverage"}); tg("setMyCommands", {"commands": [
            {"command": "start", "description": "Start"},
            {"command": "vip", "description": "💎 Join VIP"},
            {"command": "proof", "description": "✅ Proof"},
            {"command": "wallet", "description": "💰 Wallet"},
        ]})
    except Exception:
        pass
    active = load_state()
    last_post_date = ""
    last_check = 0
    last_vip_check = 0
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
        if time.time() - last_vip_check >= 3600:
            last_vip_check = time.time()
            try:
                check_vip_expiry()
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
            sender = msg.get("from", {}).get("id")
            try:
                cp = u.get("channel_post") or {}
                cp_chat = cp.get("chat", {})
                cp_title = cp_chat.get("title") or ""
                if cp_chat.get("id") and (
                    "VIP" in cp_title
                    or cp_title.startswith("NexSignal")
                    or cp_chat.get("username") == "NEXISIGNAL"
                ):
                    if VIP.get("chat_id") != cp_chat["id"]:
                        VIP["chat_id"] = cp_chat["id"]
                        save_vip()
                        tg("sendMessage", {
                            "chat_id": ADMIN_ID,
                            "text": "✅ VIP channel set una bn.",
                        })
                if msg.get("photo") and sender:
                    username = msg.get("from", {}).get("username") or ""
                    plan = VIP.setdefault("pending", {}).get(str(sender), "monthly")
                    tg("sendPhoto", {
                        "chat_id": ADMIN_ID,
                        "photo": msg["photo"][-1]["file_id"],
                        "caption": f"💎 VIP payment ({plan})\nUser: @{username}\nID: {sender}",
                        "reply_markup": {"inline_keyboard": [[
                            {"text": "✅ Approve", "callback_data": f"approve:{sender}:{plan}"},
                            {"text": "❌ Reject", "callback_data": f"reject:{sender}"},
                        ]]},
                    })
                    tg("sendMessage", {
                        "chat_id": chat,
                        "text": "✅ Screenshot received. We will check it and send your VIP link.",
                    })
                if text.startswith("/start") and chat:
                    tg("sendMessage", {
                        "chat_id": chat,
                        "text": "📈 NexSignal VIP\n🔥 5 signals daily",
                        "reply_markup": {
                            "keyboard": [
                                [{"text": "💎 Join VIP"}, {"text": "✅ Proof"}],
                                [{"text": "📈 Signals"}, {"text": "👤 Profile"}],
                                [{"text": "💰 Wallet"}, {"text": "💬 Contact"}],
                                [{"text": "🌐 Language"}],
                            ],
                            "resize_keyboard": True,
                            "is_persistent": True,
                        },
                    })
                elif text == "💎 Join VIP" and chat:
                    tg("sendMessage", {"chat_id": chat, "text": vip_text(), "reply_markup": vip_keyboard()})
                elif text == "✅ Proof" and chat:
                    tg("sendMessage", {"chat_id": chat, "text": profit_text(active)})
                elif text == "📈 Signals" and chat:
                    tg("sendMessage", {
                        "chat_id": chat,
                        "text": "🔒 Signals are VIP only.\n💎 Join VIP to get 5 signals daily.",
                        "reply_markup": vip_keyboard(),
                    })
                elif text == "👤 Profile" and chat:
                    tg("sendMessage", {"chat_id": chat, "text": profile_text(sender)})
                elif text == "💰 Wallet" and chat:
                    tg("sendMessage", {"chat_id": chat, "text": wallet_text(sender), "reply_markup": wallet_keyboard()})
                elif text == "💬 Contact" and chat:
                    tg("sendMessage", {"chat_id": chat, "text": "💬 Support: @JLX1290"})
                elif text == "🌐 Language" and chat:
                    tg("sendMessage", {"chat_id": chat, "text": "🌐 Language: English"})
                elif text.startswith("/wallet") and chat:
                    tg("sendMessage", {"chat_id": chat, "text": wallet_text(sender), "reply_markup": wallet_keyboard()})
                elif text.startswith("/vip") and chat:
                    tg("sendMessage", {"chat_id": chat, "text": vip_text(), "reply_markup": vip_keyboard()})
                elif text.startswith("/post") and sender == ADMIN_ID:
                    post_daily(active)
                elif (text.startswith("/profit") or text.startswith("/proof")) and chat:
                    tg("sendMessage", {"chat_id": chat, "text": profit_text(active)})
                elif text.startswith("/signal") and chat:
                    tg("sendMessage", {
                        "chat_id": chat,
                        "text": "🔒 Signals are VIP only.\n💎 Join VIP to get 5 signals daily.",
                        "reply_markup": vip_keyboard(),
                    })
                cb = u.get("callback_query")
                if cb:
                    data = cb.get("data", "")
                    cb_chat = cb["message"]["chat"]["id"]
                    if data.startswith("topup:"):
                        amount = int(data.split(":", 1)[1])
                        VIP.setdefault("pending", {})[str(cb.get("from", {}).get("id"))] = f"topup{amount}"
                        save_vip()
                        tg("sendMessage", {"chat_id": cb_chat, "text": topup_payment_text(amount)})
                    elif data.startswith("walletpay:"):
                        plan = data.split(":", 1)[1]
                        prices = {"monthly": VIP_PRICE, "6month": VIP_6MONTH_PRICE, "lifetime": VIP_LIFETIME_PRICE}
                        price = prices.get(plan, VIP_PRICE)
                        user_id = cb.get("from", {}).get("id")
                        if wallet_balance(user_id) < price:
                            tg("sendMessage", {
                                "chat_id": cb_chat,
                                "text": f"💰 Not enough balance. Balance: ${wallet_balance(user_id):.2f}\nTop up: /wallet",
                            })
                        else:
                            VIP.setdefault("wallets", {})[str(user_id)] = wallet_balance(user_id) - price
                            save_vip()
                            if approve_vip(user_id, plan):
                                tg("sendMessage", {
                                    "chat_id": cb_chat,
                                    "text": f"💰 Paid from wallet. Balance: ${wallet_balance(user_id):.2f}",
                                })
                            else:
                                VIP["wallets"][str(user_id)] = wallet_balance(user_id) + price
                                save_vip()
                                tg("sendMessage", {"chat_id": cb_chat, "text": "VIP is not ready yet. Your balance was not charged."})
                    elif data == "proof":
                        tg("sendMessage", {"chat_id": cb_chat, "text": profit_text(active)})
                    elif data.startswith("plan:"):
                        plan = data.split(":", 1)[1]
                        VIP.setdefault("pending", {})[str(cb.get("from", {}).get("id"))] = plan
                        save_vip()
                        prices = {"monthly": VIP_PRICE, "6month": VIP_6MONTH_PRICE, "lifetime": VIP_LIFETIME_PRICE}
                        price = prices.get(plan, VIP_PRICE)
                        user_id = cb.get("from", {}).get("id")
                        if wallet_balance(user_id) >= price:
                            tg("sendMessage", {
                                "chat_id": cb_chat,
                                "text": f"💰 Wallet balance: ${wallet_balance(user_id):.2f}\nPrice: ${price}",
                                "reply_markup": {"inline_keyboard": [[
                                    {"text": "✅ Pay with Wallet", "callback_data": f"walletpay:{plan}"}
                                ]]},
                            })
                        tg("sendMessage", {"chat_id": cb_chat, "text": plan_payment_text(plan)})
                    elif data == "vip":
                        tg("sendMessage", {"chat_id": cb_chat, "text": vip_text(), "reply_markup": vip_keyboard()})
                    elif data.startswith("approve:") and cb.get("from", {}).get("id") == ADMIN_ID:
                        parts = data.split(":")
                        user_id = int(parts[1])
                        plan = parts[2] if len(parts) > 2 else "monthly"
                        if plan.startswith("topup"):
                            amount = int(plan.replace("topup", "") or 0)
                            VIP.setdefault("wallets", {})[str(user_id)] = wallet_balance(user_id) + amount
                            save_vip()
                            tg("sendMessage", {
                                "chat_id": user_id,
                                "text": f"✅ Top up approved!\n💰 Balance: ${wallet_balance(user_id):.2f}",
                            })
                            tg("sendMessage", {
                                "chat_id": ADMIN_ID,
                                "text": f"✅ Top up ${amount} set una: {user_id}",
                            })
                        elif approve_vip(user_id, plan):
                            tg("sendMessage", {
                                "chat_id": ADMIN_ID,
                                "text": f"✅ VIP link eka yawwa: {user_id}",
                            })
                        else:
                            tg("sendMessage", {
                                "chat_id": ADMIN_ID,
                                "text": "Bn, VIP channel eka set na.",
                            })
                    elif data.startswith("reject:") and cb.get("from", {}).get("id") == ADMIN_ID:
                        user_id = int(data.split(":", 1)[1])
                        tg("sendMessage", {
                            "chat_id": user_id,
                            "text": "❌ Payment not confirmed. Support: @JLX1290",
                        })
                    elif data in COINS:
                        tg("sendMessage", {
                            "chat_id": cb_chat,
                            "text": "🔒 Signals are VIP only.\n💎 Join VIP to get 5 signals daily.",
                            "reply_markup": vip_keyboard(),
                        })
            except Exception:
                pass

if __name__ == "__main__":
    main()
