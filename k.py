"""Tiny read-only client for Kalshi's public endpoints, paced at ~5 calls a second."""
import json, time, urllib.request, urllib.parse, urllib.error
B="https://api.elections.kalshi.com/trade-api/v2"
GAP=0.2; _t=0.0
def get(path, tries=8, **q):
    global _t
    url=B+path+("?"+urllib.parse.urlencode(q) if q else "")
    for i in range(tries):
        time.sleep(max(0,_t-time.monotonic())); _t=time.monotonic()+GAP
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"research"}),timeout=60) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in(400,404): return None
        except Exception: pass
        time.sleep(min(20,.7*2**i))
    raise RuntimeError(url)
def pages(path,key,**q):
    cur=None
    while True:
        d=get(path,**q,**({"cursor":cur} if cur else {})) or {}
        yield from d.get(key,[]); cur=d.get("cursor")
        if not cur or not d.get(key): return
