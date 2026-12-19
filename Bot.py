import os,json,urllib.request,time
TOKEN=os.environ["BOT_TOKEN"]
def tg(m,d):
 r=urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{m}",data=json.dumps(d).encode(),headers={"Content-Type":"application/json"})
 return json.load(urllib.request.urlopen(r,timeout=30))
def klines(sym):
 r=urllib.request.Request(f"https://api.binance.com/api/v3/klines?symbol={sym}USDT&interval=1h&limit=50",headers={"User-Agent":"Mozilla/5.0"})
 return [float(x[4]) for x in json.load(urllib.request.urlopen(r,timeout=30))]
def rsi(c):
 g=l=0
 for i in range(1,15):
  d=c[-i]-c[-i-1]
  if d>0:g+=d
  else:l-=d
 return 100 if l==0 else 100-100/(1+g/l)
def signal(sym):
 c=klines(sym);p=c[-1];ma=sum(c[-20:])/20;r=rsi(c)
 s="BUY 🟢" if p>ma and r<70 else "SELL 🔴" if p<ma and r>30 else "WAIT 🟡"
 d="LONG 🟢" if s.startswith("BUY") else "SHORT 🔴" if s.startswith("SELL") else "WAIT 🟡"
 sl=p*0.98 if d.startswith("LONG") else p*1.02;tp=p*1.04 if d.startswith("LONG") else p*0.96
 return f"📈 {sym}USDT\nEntry: ${p:,.2f}\n{d}\nTP: ${tp:,.2f}\nSL: ${sl:,.2f}\nLeverage: 10x\nRSI: {r:.0f}\nNot financial advice."
import datetime
last=""
offset=0
while True:
 now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30)))
 if now.hour==9 and now.minute==0 and last!=str(now.date()):
  last=str(now.date())
  try:tg("sendMessage",{"chat_id":"@NEXISIGNAL","text":"📊 Daily Signals\n\n"+"\n\n".join(signal(x) for x in ["BTC","ETH","SOL","XRP","DOGE"])})
  except Exception:pass
 try:ups=tg("getUpdates",{"offset":offset,"timeout":25}).get("result",[])
 except Exception:time.sleep(5);continue
 for u in ups:
  offset=u["update_id"]+1;msg=u.get("message") or {};t=msg.get("text","");chat=msg.get("chat",{}).get("id")
  if t.startswith("/start"):
   tg("sendMessage",{"chat_id":chat,"text":"📈 NexSignal\n\nChoose coin:","reply_markup":{"inline_keyboard":[[{"text":"BTC","callback_data":"BTC"},{"text":"ETH","callback_data":"ETH"}],[{"text":"SOL","callback_data":"SOL"},{"text":"XRP","callback_data":"XRP"}]]}})
  elif t.startswith("/post"):
   tg("sendMessage",{"chat_id":"@NEXISIGNAL","text":"📊 Daily Signals\n\n"+"\n\n".join(signal(x) for x in ["BTC","ETH","SOL","XRP","DOGE"])})
  elif t.startswith("/signal"):
   tg("sendMessage",{"chat_id":chat,"text":"\n\n".join(signal(x) for x in ["BTC","ETH","SOL","XRP","DOGE"])})
  cb=u.get("callback_query")
  if cb:tg("sendMessage",{"chat_id":cb["message"]["chat"]["id"],"text":signal(cb["data"])})
