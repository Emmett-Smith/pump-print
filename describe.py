"""Pictures of the result, made after the test. Descriptive only: nothing here changes a method."""
import json, numpy as np, pandas as pd
from evaluate import ll, per_event, TEST
q=pd.read_pickle("data/raw/scored.pkl"); q["L_mkt"]=ll(q.iso,q.yes); q["L_hist"]=ll(q.p_hist,q.yes)
e=q.groupby(["ev","state","day","hour"]).agg(m=("L_mkt","mean"),h=("L_hist","mean"),wide=("wide","mean"),vol=("vol","sum"),z=("z","first"),mu=("mu","first"),hm=("hm","first")).reset_index()
e["wk"]=e.day-pd.to_timedelta((e.day.dt.dayofweek),unit="D"); out={}
w=e.groupby(["wk","hour"]).agg(m=("m","mean"),h=("h","mean"),wide=("wide","mean"),n=("ev","nunique")).reset_index()
out["weeks"]=[[str(r.wk.date()),int(r.hour),round(r.m,4),round(r.h,4),round(r.wide,3),int(r.n)] for r in w.itertuples()]
t=e[e.day>=TEST]; s=t.groupby(["state","hour"]).agg(m=("m","mean"),h=("h","mean"),mv=("z",lambda x:x.abs().median()),em=("mu","size")).reset_index()
t=t.assign(am=(t.z-t.mu).abs(),ah=(t.z-t.hm).abs()); s=t.groupby(["state","hour"]).agg(m=("m","mean"),h=("h","mean"),mv=("z",lambda x:x.abs().median()),am=("am","median"),ah=("ah","median")).reset_index()
out["states"]=[[r.state,int(r.hour),*[round(float(x),3) for x in(r.m,r.h,r.mv,r.am,r.ah)]] for r in s.itertuples()]
json.dump(out,open("data/describe.json","w"))
if __name__=="__main__":
    print(w[w.hour.isin([10,12,18])].pivot(index="wk",columns="hour",values=["m","h","wide"]).round(3).to_string())
    x=s[s.hour==12].assign(d=lambda z:z.m-z.h).sort_values("d"); print(x.head(6).round(3).to_string()); print(x.tail(8).round(3).to_string()); print("states where history beats raw market at noon",(x.d>0).sum(),"of",len(x)," at 10",(lambda y:(y.m>y.h).sum())(s[s.hour==10]))
