"""Score the forecasts. `fit` works only on Aug 24 - Oct 14 (last third held back inside it); `test` opens Oct 15 - Nov 14 once."""
import sys, json, os, pickle, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from history import frame, Model, CUT, ADJ, BLOCKS
from market import markets, quotes, read, HOURS, sig
TEST="2026-10-15"; END="2026-11-14"
lg=lambda p: np.log(p/(1-p))
def ll(p,y): p=np.clip(p,.002,.998); return -(y*np.log(p)+(1-y)*np.log(1-p))
def prices():
    """Archived AAA pages, with days the archive missed filled by Kalshi's official settlement values (the same number)."""
    a=pd.read_csv("data/aaa_state_daily.csv.gz"); m=markets().query("state not in ['US','DIESEL']").dropna(subset=["value"]).drop_duplicates(["state","day"])
    m=pd.DataFrame({"day":m.day.dt.strftime("%Y-%m-%d"),"state":m.state,"regular":m.value}); j=a.merge(m,on=["day","state"]); gap=(j.regular_x-j.regular_y).abs()
    print("archive vs settlement:",len(j),"state-days in both,",int((gap>.0002).sum()),"differ")
    return pd.concat([a,m]).drop_duplicates(["day","state"],keep="first").sort_values(["day","state"])
def build():
    X=frame(prices()); M=Model().fit(X[X.day<CUT])
    L=X[X.day>=CUT].copy(); L["hm"],L["hs"]=M.predict(L)
    q=read(quotes(markets().query("state not in ['US','DIESEL']"))); q=q[q.day<=END]
    q=q.merge(L[["state","day","hm","hs","scale","last"]].rename(columns={"last":"aaa_prev"}),on=["state","day"])
    assert (q.prev-q.aaa_prev).abs().max()<2e-3, "archive and settlement disagree"
    q["c"]=(q.k-q.prev)*100; q["p_hist"]=M.above(q.hm.values,q.hs.values,q.c.values)
    # what every other state's market says beyond the history forecast, trusted by how tight its book is
    g=q.groupby(["day","hour","state"]).agg(mu=("mu","first"),hm=("hm","first"),hs=("hs","first"),w=("wide","mean")).reset_index()
    g["s"]=((g.mu-g.hm)/g.hs).clip(-3,3); g["w"]=1/(g.w+.05)**2; out=[]
    for (d,h),z in g.groupby(["day","hour"]):
        s,w,st=z.s.values,z.w.values,z.state.values
        for i,a in enumerate(st):
            o=np.arange(len(st))!=i; n=np.array([b in ADJ[a] for b in st])&o
            us=(s[o]*w[o]).sum()/(w[o].sum()+30); nb=(s[n]*w[n]).sum()/(w[n].sum()+30) if n.any() else 0.
            out.append((d,h,a,us,nb))
    q=q.merge(pd.DataFrame(out,columns="day hour state o_us o_nb".split()),on=["day","hour","state"]); q["z"]=(q.value-q.prev)*100
    q["ev"]=q.state+q.day.dt.strftime("%Y%m%d"); return q,M
READS=("mid","iso","isot","par")
class Stack:
    """Logistic blend, one per hour. Every state-day weighs the same."""
    def __init__(s,kind,rd): s.kind,s.rd=kind,rd
    def feats(s,q):
        m=lg(q[s.rd].clip(.005,.995)).values; w=q.wide.values; f=[m,m*w,np.ones(len(q))*0]
        if s.kind in("comb","hist"): h=lg(np.clip(q.p_hist,.005,.995)).values
        if s.kind=="hist": return np.c_[h,0*h]
        if s.kind=="comb":
            sh=s.o.predict(q[["o_us","o_nb"]].values)*q.hs.values; hx=lg(np.clip(s.M.above(q.hm.values+sh,q.hs.values,q.c.values),.005,.995)); f+=[h,h*w,hx,hx*w]
        return np.c_[tuple(f)]
    def fit(s,q,M):
        s.M=M; e=q.drop_duplicates("ev"); s.o=Ridge(20).fit(e[["o_us","o_nb"]].values,((e.z-e.hm)/e.hs).clip(-4,4)); F=s.feats(q); s.sd=F.std(0)+1e-9
        s.l=LogisticRegression(C=.3,max_iter=500).fit(F/s.sd,q.yes,sample_weight=1/q.groupby("ev").k.transform("size")); return s
    def predict(s,q): return s.l.predict_proba(s.feats(q)/s.sd)[:,1]
def boot(day,v,n=4000,seed=0):
    d=pd.Series(np.asarray(v)).groupby(np.asarray(day)).agg(["sum","size"]).values; r=np.random.default_rng(seed); i=r.integers(0,len(d),(n,len(d)))
    b=d[i,0].sum(1)/d[i,1].sum(1); return [float(np.mean(v)),*map(float,np.percentile(b,[2.5,97.5]))]
def evs(q,p): return ll(p,q.yes.values)
def per_event(q,x): return pd.DataFrame({"ev":q.ev.values,"day":q.day.values,"x":x}).groupby(["ev","day"]).x.mean().reset_index()
def fee(p): return np.ceil(7*p*(1-p)-1e-9)/100
def money(q,p,margin=.03):
    """Signal on this hour's screen, filled at the next hour's quote, one contract per state-day, where real trades happened."""
    z=q.assign(p=p); z["ey"]=z.p-z.ask-fee(z.ask); z["en"]=z.bid-z.p-fee(z.bid); z["e"]=z[["ey","en"]].max(axis=1)
    z=z[(z.e>margin)&(np.where(z.ey>=z.en,z.ask<.98,z.bid>.02))].sort_values("e",ascending=False).drop_duplicates("ev"); by=z.ey>=z.en
    cost=np.where(by,z.nask,1-z.nbid); ok=(cost<.99)&(z.nvol>=1)
    z=z.assign(cost=cost,pay=np.where(by,z.yes,1-z.yes)); z["gain"]=z.pay-z.cost-fee(z.cost); return z[ok]
def score(tr,te,M,rd):
    R={}
    for h in HOURS:
        a,b=tr[tr.hour==h],te[te.hour==h]
        if len(a)<400 or len(b)<100: continue
        P={"yesterday":None,"market raw":b[rd].values,"market":Stack("mkt",rd).fit(a,M).predict(b),"history":b.p_hist.values,"history recal":Stack("hist",rd).fit(a,M).predict(b),"combined":Stack("comb",rd).fit(a,M).predict(b)}
        P["yesterday"]=M.above(np.zeros(len(b)),b.scale.values*1.0,b.c.values)
        L={k:per_event(b,evs(b,v)) for k,v in P.items()}; r={"n":int(b.ev.nunique()),"days":int(b.day.nunique()),"wide":float(b.wide.mean()),"ll":{k:float(v.x.mean()) for k,v in L.items()}}
        r["combined-market"]=boot(L["market"].day,L["combined"].x-L["market"].x); r["history-market"]=boot(L["market"].day,L["history recal"].x-L["market"].x)
        e=b.drop_duplicates("ev"); r["miss"]={"yesterday":float(e.z.abs().median()),"market":float((e.z-e.mu).abs().median()),"history":float((e.z-e.hm).abs().median())}
        for k in("market","combined"):
            t=money(b,P[k]); r["money "+k]={"n":len(t),"per":boot(t.day,t.gain.values) if len(t)>5 else None,"cost":float(t.cost.sum()),"gain":float(t.gain.sum())}
        R[h]=r
    return R
def show(R):
    for h,r in R.items():
        print(f"{h:>2}h n={r['n']} days={r['days']} spread={r['wide']:.2f} |"," ".join(f"{k} {v:.4f}" for k,v in r["ll"].items())); print("     comb-mkt %+.4f [%+.4f, %+.4f]  hist-mkt %+.4f [%+.4f, %+.4f]"%(*r["combined-market"],*r["history-market"]),"median miss",{k:round(v,2) for k,v in r["miss"].items()})
        for k in("market","combined"):
            m=r["money "+k]; print("     trades on",k,m["n"],"gain/contract",None if not m["per"] else "%+.3f [%+.3f, %+.3f]"%tuple(m["per"]))
if __name__=="__main__":
    q,M=build(); A=q[q.day<TEST]; ds=np.sort(A.day.unique()); print("fitting days",len(ds),"state-days",A.ev.nunique())
    if sys.argv[1]=="fit":
        c=ds[int(len(ds)*2/3)]; a,b=A[A.day<c],A[A.day>=c]; res={}
        for rd in READS:
            res[rd]=np.mean([per_event(b[b.hour==h],evs(b[b.hour==h],Stack("mkt",rd).fit(a[a.hour==h],M).predict(b[b.hour==h]))).x.mean() for h in HOURS if len(a[a.hour==h])>400 and len(b[b.hour==h])>100])
        print("market readings, log loss",{k:round(float(v),4) for k,v in res.items()}); rd=min(res,key=res.get); json.dump({"reading":rd,"scores":res},open("data/choice.json","w"),default=float); show(score(a,b,M,rd))
    if sys.argv[1]=="test":
        rd=json.load(open("data/choice.json"))["reading"]; T=q[q.day>=TEST]; R=score(A,T,M,rd); show(R); json.dump(R,open("data/results.json","w"),indent=1,default=float); q.to_pickle("data/raw/scored.pkl")
