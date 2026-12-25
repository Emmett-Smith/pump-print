"""Read each state's ladder of contracts at a clock time and turn it into probabilities."""
import collections, datetime as D, gzip, json, sqlite3
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
from sklearn.isotonic import IsotonicRegression
from scipy.optimize import minimize
ET=ZoneInfo("America/New_York"); HOURS=(10,12,15,18,21)
def num(v):
    try: return float(str(v).replace("$","").replace(",",""))
    except Exception: return np.nan
def markets():
    m=pd.DataFrame(json.load(gzip.open("data/markets.json.gz","rt"))); m["state"]=m.series.str[9:].where(m.series.str.startswith("KXAAAGASD"),"DIESEL").replace("","US")
    m["day"]=pd.to_datetime(m.event_ticker.str.split("-").str[1],format="%y%b%d"); m["value"]=m.expiration_value.map(num); m["k"]=m.floor_strike.astype(float); m["yes"]=(m.result=="yes").astype(int)
    m["open_ts"]=pd.to_datetime(m.open_time).astype("int64")//10**9 if str(pd.to_datetime(m.open_time).dtype).startswith("datetime64[ns") else pd.to_datetime(m.open_time).map(lambda t:int(t.timestamp()))
    return m
def ts(day,h): return int(D.datetime(day.year,day.month,day.day,h,tzinfo=ET).timestamp())
def quotes(m,hours=HOURS,n=8,path="data/raw/candles.sqlite"):
    """One row per state-day, hour and strike: quotes on screen at that hour, and what happened in the following hour."""
    db=dict(sqlite3.connect(f"file:{path}?mode=ro",uri=True).execute("select ticker,rows from c")); px=m.dropna(subset=["value"]).drop_duplicates(["state","day"]).set_index(["state","day"]).value
    out=[]
    for (s,d),g in m[m.result.isin(["yes","no"])].groupby(["state","day"]):
        p=px.get((s,d-pd.Timedelta(days=1)))
        if p is None: continue
        g=g.assign(gap=(g.k-p).abs()).sort_values(["gap","k"]); c={t:json.loads(db[t]) for t in g.ticker if t in db}
        for h in hours:
            t0=ts(d-pd.Timedelta(days=1),h); q=g[g.open_ts<=t0-1800].head(n)
            if len(q)<4 or any(t not in c for t in q.ticker): continue
            for r in q.itertuples():
                past=[x for x in c[r.ticker] if x[0]<=t0 and x[1] is not None and x[2] is not None]
                nxt=[x for x in c[r.ticker] if t0<x[0]<=t0+3600]
                b,a=(past[-1][1],past[-1][2]) if past else (0.,1.); tr=[(x[0],x[5]) for x in past if x[5]]
                nb,na,nv=(nxt[-1][1],nxt[-1][2],nxt[-1][3] or 0) if nxt else (b,a,0)
                out.append((s,d,h,r.ticker,r.k,p,r.value,r.yes,b,a,tr[-1][1] if tr else np.nan,(t0-tr[-1][0])/3600 if tr else np.nan,sum(x[3] or 0 for x in past),nb,na,nv))
    return pd.DataFrame(out,columns="state day hour ticker k prev value yes bid ask last last_age vol nbid nask nvol".split())
sig=lambda x:1/(1+np.exp(-x))
def read(q):
    """Three ways to read a ladder. Each group is one state-day at one hour."""
    q=q.sort_values(["state","day","hour","k"]).reset_index(drop=True); q["mid"]=((q.bid+q.ask)/2).clip(.005,.995); q["wide"]=(q.ask-q.bid).clip(0,1)
    lt=q["last"]; q["pt"]=np.where((lt>=q.bid)&(lt<=q.ask)&(q.last_age<=3),lt,q.mid).clip(.005,.995)
    n=len(q); iso=np.empty(n); isot=np.empty(n); par=np.empty(n); mu=np.empty(n); sd=np.empty(n)
    for ix in q.groupby(["state","day","hour"]).indices.values():
        k=q.k.values[ix]; w=1/(q.wide.values[ix]+.02)**2; x=(k-q.prev.values[ix[0]])*100
        iso[ix]=IsotonicRegression(increasing=False,out_of_bounds="clip").fit(k,q.mid.values[ix],sample_weight=w).predict(k)
        isot[ix]=IsotonicRegression(increasing=False,out_of_bounds="clip").fit(k,q.pt.values[ix],sample_weight=w).predict(k)
        y=q.pt.values[ix]; ww=w/w.sum(); f=lambda z:(ww*(sig((z[0]-x)/np.exp(z[1]))-y)**2).sum()+1e-4*(z[1]+.5)**2+1e-6*z[0]**2
        best=min((minimize(f,[a,-1.],method="Nelder-Mead",options={"xatol":.01,"fatol":1e-7,"maxiter":160}) for a in(x[np.argmin(abs(iso[ix]-.5))],)),key=lambda r:r.fun)
        mu[ix],sd[ix]=best.x[0],np.exp(np.clip(best.x[1],-4,3)); par[ix]=sig((mu[ix]-x)/sd[ix])
    q["iso"],q["isot"],q["par"],q["mu"],q["sd"]=iso.clip(.005,.995),isot.clip(.005,.995),par.clip(.005,.995),mu,sd
    return q
