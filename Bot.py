import os,json,urllib.request,time
TOKEN=os.environ["BOT_TOKEN"]
def tg(m,d):
 r=urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{m}",data=json.dumps(d).encode(),headers={"Content-Type":"application/json"})
 return json.load(urllib.request.urlopen(r,timeout=30))
def price():
 r=urllib.request.Request("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",headers={"User-Agent":"Mozilla/5.0"})
 return float(json.load(urllib.request.urlopen(r,timeout=30))["price"])
offset=0
while True:
 try: ups=tg("getUpdates",{"offset":offset,"timeout":25}).get("result",[])
 except Exception: time.sleep(5); continue
 for u in ups:
  offset=u["update_id"]+1; msg=u.get("message") or {}; t=msg.get("text","")
  if t.startswith("/start"):
   tg("sendMessage",{"chat_id":msg["chat"]["id"],"text":"📈 NexSignal\n\n/signal - BTC signal\nNot financial advice."})
  elif t.startswith("/signal"):
   p=price(); tg("sendMessage",{"chat_id":msg["chat"]["id"],"text":f"📈 BTCUSDT\nPrice: ${p:,.2f}\nSignal: WAIT\nNot financial advice."})
