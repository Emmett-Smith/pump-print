"""Hourly bid, ask and volume for the state markets. Strikes nearest yesterday's official price come first. Resumable."""
import collections, datetime as D, gzip, json, sqlite3, sys, threading, time, calendar, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
B="https://api.elections.kalshi.com/trade-api/v2"; GAP=0.145
_l=threading.Lock(); _n=0.0
def get(url):
    global _n
    for i in range(8):
        with _l: w=max(0,_n-time.monotonic()); _n=max(_n,time.monotonic())+GAP
        time.sleep(w)
        try:
            with urllib.request.urlopen(urllib.request.Request(B+url,headers={"User-Agent":"research"}),timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in(400,404): return {}
        except Exception: pass
        time.sleep(min(20,.7*2**i))
    return None
iso=lambda s: calendar.timegm(time.strptime(s[:19],"%Y-%m-%dT%H:%M:%S"))
def value(x):
    try: return float(x["expiration_value"].replace("$","").replace(",",""))
    except Exception: return None
def plan():
    m=json.load(gzip.open("data/markets.json.gz","rt")); ev=collections.defaultdict(list); px={}
    for x in m:
        if x["series"]=="KXAAAGASD" and x["open_time"]<"2026-08-01" or x["floor_strike"] is None: continue
        d=D.datetime.strptime(x["event_ticker"].split("-")[1],"%y%b%d").date(); x["d"]=d; ev[x["series"],d].append(x)
        if value(x): px[x["series"],d]=value(x)
    out=[]
    for (s,d),xs in ev.items():
        p=px.get((s,d-D.timedelta(1)))
        if p is None: continue
        xs.sort(key=lambda x:abs(x["floor_strike"]-p)); out+=[(i//8,s in("KXAAAGASD","KXDIESELD"),d.isoformat(),x) for i,x in enumerate(xs[:24])]
    out.sort(key=lambda z:z[:3]); return [z[3] for z in out]
def one(x):
    hist=x["settlement_ts"] and x["settlement_ts"]<"2026-11-08"
    a,b=iso(x["open_time"]),iso(x["close_time"])
    q=f"start_ts={a}&end_ts={b}&period_interval=60"
    if hist: d=get(f"/historical/markets/{x['ticker']}/candlesticks?{q}")
    else: d=get(f"/series/{x['series']}/markets/{x['ticker']}/candlesticks?{q}")
    if d is None: return x["ticker"],None
    f=lambda v: None if v in(None,"") else float(v)
    r=[]
    for c in d.get("candlesticks",[]):
        g=lambda k,j: f((c.get(k) or {}).get(j, (c.get(k) or {}).get(j+"_dollars")))
        r.append([c["end_period_ts"],g("yes_bid","close"),g("yes_ask","close"),f(c.get("volume",c.get("volume_fp"))),g("price","mean"),g("price","close")])
    return x["ticker"],json.dumps(r)
if __name__=="__main__":
    db=sqlite3.connect("data/raw/candles.sqlite"); db.execute("create table if not exists c(ticker text primary key, rows text)")
    have={r[0] for r in db.execute("select ticker from c")}; todo=[x for x in plan() if x["ticker"] not in have]
    print("todo",len(todo),flush=True); t0=time.time()
    if len(sys.argv)>1: todo=todo[:int(sys.argv[1])]
    with ThreadPoolExecutor(7) as ex:
        for n,(t,r) in enumerate(ex.map(one,todo),1):
            if r is not None: db.execute("insert or replace into c values(?,?)",(t,r))
            if n%200==0: db.commit(); print(n,round(time.time()-t0),flush=True)
    db.commit(); print("done",flush=True)
