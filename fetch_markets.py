"""Every daily gas-price market Kalshi listed for the 50 states, DC, the US and diesel, with its official result."""
import k, gzip, json
ST="AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
KEEP=("ticker","event_ticker","open_time","close_time","floor_strike","strike_type","result","expiration_value","settlement_ts","volume_fp","last_price_dollars")
out=[]
for s in ["KXAAAGASD"+x for x in ST]+["KXAAAGASD","KXDIESELD"]:
    seen={}
    for p in ("/historical/markets","/markets"):
        for m in k.pages(p,"markets",series_ticker=s,limit=1000): seen[m["ticker"]]={"series":s,**{c:m.get(c) for c in KEEP}}
    out+=seen.values(); print(s,len(seen),flush=True)
gzip.open("data/markets.json.gz","wt").write(json.dumps(out)); print(len(out))
