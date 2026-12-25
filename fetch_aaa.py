"""Archived copies of AAA's state table (Internet Archive), one a day. Resumable; two polite workers."""
import gzip, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
RAW="data/raw/aaa"; URL="https://web.archive.org/web/{}id_/https://gasprices.aaa.com/state-gas-price-averages/"
def one(ts):
    p=f"{RAW}/{ts}.html.gz"
    if os.path.exists(p): return "have"
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(ts),headers={"User-Agent":"academic research","Accept-Encoding":"gzip"}),timeout=45) as r:
                b=r.read()
                if b[:2]==b"\x1f\x8b": b=gzip.decompress(b)
            with gzip.open(p+".tmp","wb") as f: f.write(b)
            os.rename(p+".tmp",p); time.sleep(.2); return "ok"
        except Exception as e: err=repr(e); time.sleep(4*(i+1))
    return ts+" "+err
rows=[l.split() for l in open("data/raw/cdx.txt")]
ts=[r[0] for r in rows if r[1] in("200","-")][::-1]   # newest first
if __name__=="__main__":
    n=0
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 2) as ex:
        for r in ex.map(one,ts):
            n+=1
            if r not in("ok","have"): print(r,flush=True)
            if n%100==0: print(n,flush=True)
