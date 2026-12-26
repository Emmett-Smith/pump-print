"""Pack the results for the offline page."""
import json, pandas as pd, numpy as np
q=pd.read_pickle("data/raw/scored.pkl"); R=json.load(open("data/results.json")); D=json.load(open("data/describe.json")); ev={}
for (s,d),g in q.groupby(["state","day"]):
    r=g.iloc[0]; hs={}
    for h,x in g.groupby("hour"): hs[int(h)]=[[int(round(k*10000)),int(round(b*100)),int(round(a*100)),int(round(p*100))] for k,b,a,p in zip(x.k,x.bid,x.ask,x.p_hist)]
    ev.setdefault(s,{})[str(d.date())]=[r.prev,r.value,round(r.prev+r.hm/100,4),hs]
open("web/data.js","w").write("window.PUMP="+json.dumps({"r":R,"d":D,"ev":ev},separators=(",",":"),default=float)+";\n")
import os; print(os.path.getsize("web/data.js")//1024,"KB",sum(map(len,ev.values())),"state-days")
open("web/summary.js","w").write("// Scores only. data.js adds the hour-by-hour prices, which are not ours to publish.\nwindow.PUMP=window.PUMP||"+json.dumps({"r":R,"d":D,"ev":{}},separators=(",",":"),default=float)+";\n")
