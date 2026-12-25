"""Price-history forecast: tomorrow's change in each state's AAA average, using only what was public this morning."""
import numpy as np, pandas as pd, sys
from sklearn.ensemble import HistGradientBoostingRegressor as H
from sklearn.linear_model import Ridge
from outside import futures, eia
ADJ={k:v.split() for k,v in dict(AL="FL GA MS TN",AZ="CA NV UT NM",AR="LA MS MO OK TN TX",CA="AZ NV OR",CO="KS NE NM OK UT WY",CT="MA NY RI",DE="MD NJ PA",DC="MD VA",FL="AL GA",GA="AL FL NC SC TN",ID="MT NV OR UT WA WY",IL="IN IA KY MO WI",IN="IL KY MI OH",IA="IL MN MO NE SD WI",KS="CO MO NE OK",KY="IL IN MO OH TN VA WV",LA="AR MS TX",ME="NH",MD="DE PA VA WV DC",MA="CT NH NY RI VT",MI="IN OH WI",MN="IA ND SD WI",MS="AL AR LA TN",MO="AR IL IA KS KY NE OK TN",MT="ID ND SD WY",NE="CO IA KS MO SD WY",NV="AZ CA ID OR UT",NH="ME MA VT",NJ="DE NY PA",NM="AZ CO OK TX",NY="CT MA NJ PA VT",NC="GA SC TN VA",ND="MN MT SD",OH="IN KY MI PA WV",OK="AR CO KS MO NM TX",OR="CA ID NV WA",PA="DE MD NJ NY OH WV",RI="CT MA",SC="GA NC",SD="IA MN MT NE ND WY",TN="AL AR GA KY MS MO NC VA",TX="AR LA NM OK",UT="AZ CO ID NV WY",VT="MA NH NY",VA="KY MD NC TN WV DC",WA="ID OR",WV="KY MD OH PA VA",WI="IL IA MI MN",WY="CO ID MT NE SD UT",AK="WA",HI="CA").items()}
CUT="2026-08-24"
BLOCKS={"own":["c1","c2","c3","c4","c5","c6","c7","s14","s28","scale","up1","since","dow"],
 "others":["us1","us2","us7","nb1","nb2","nb7","lead1"],
 "grades":["prem1","prem7","die1","die7","spr"],
 "futures":["margin"]+[f"{a}{n}" for a in("RB","HO","CL") for n in(1,3,5,10,20)]+["ZC5"],
 "official":["stk","dem","util"]}
def frame(aaa):
    a=aaa.copy(); a["day"]=pd.to_datetime(a.day); P={c:a.pivot(index="day",columns="state",values=c) for c in("regular","premium","diesel")}
    days=pd.date_range(P["regular"].index.min(),P["regular"].index.max()); P={k:v.reindex(days) for k,v in P.items()}
    R=P["regular"]; C=R.diff()*100                                   # cents; C[t] is known on the morning of t
    f={}
    for n in range(1,8): f[f"c{n}"]=C.shift(n-1)
    G=R.ffill(limit=3)*100
    f["s14"]=G-G.shift(14); f["s28"]=G-G.shift(28)
    f["scale"]=C.abs().rolling(30,min_periods=12).mean()+.05
    jump=C>2.5; f["up1"]=jump.astype(float); idx=pd.DataFrame(np.arange(len(days))[:,None]*np.ones(C.shape[1]),days,C.columns)
    f["since"]=(idx-idx.where(jump).ffill()).clip(upper=60).fillna(60)
    us=C.mean(axis=1); wide=lambda s: pd.DataFrame(np.repeat(s.values[:,None],C.shape[1],1),s.index,C.columns)
    usg=G.mean(axis=1); f["us1"],f["us2"],f["us7"]=wide(us),wide(us.shift(1)),wide(usg-usg.shift(7))
    nb=lambda X: pd.DataFrame({s:X[[z for z in ADJ[s] if z in X]].mean(axis=1) for s in C.columns})
    f["nb1"],f["nb2"],f["nb7"]=nb(C),nb(C.shift(1)),nb(G-G.shift(7)); f["lead1"]=f["nb1"]-C
    pr,di=P["premium"]*100,P["diesel"]*100
    f["prem1"]=pr.diff(); f["prem7"]=pr-pr.shift(7); f["die1"]=di.diff(); f["die7"]=di-di.shift(7); f["spr"]=(pr-R*100)-(pr-R*100).rolling(60,min_periods=20).mean()
    F=futures()*100; F=F.reindex(pd.date_range(F.index.min(),max(days.max(),F.index.max()))).ffill()
    F=F.shift(1).reindex(days)                                       # row t holds the settlement of t-1, the last one before the morning of t
    m=G.sub(F["RB"],axis=0); f["margin"]=m-m.rolling(180,min_periods=40).mean()
    bd=lambda n:{1:1,3:3,5:7,10:14,20:28}[n]
    for a_ in("RB","HO","CL"):
        for n in(1,3,5,10,20): f[f"{a_}{n}"]=wide(F[a_]-F[a_].shift(bd(n)))
    f["ZC5"]=wide(F["ZC"]-F["ZC"].shift(7))
    e=eia(); e=pd.DataFrame({"stk":e.stocks.diff(),"dem":e.demand.rolling(4).mean().pct_change(4)*100,"util":e.util}).reindex(days,method="ffill")
    for c in e: f[c]=wide(e[c])
    X=pd.concat({k:v.stack(future_stack=True) for k,v in f.items()},axis=1); X.index.names=["t0","state"]; X=X.reset_index()
    X["dow"]=(X.t0.dt.dayofweek+1)%7                               # weekday of the day being forecast
    y=C.shift(-1).stack(future_stack=True).rename("y"); y.index.names=["t0","state"]
    lv=R.stack(future_stack=True).rename("last"); lv.index.names=["t0","state"]
    X=X.merge(y.reset_index(),on=["t0","state"]).merge(lv.reset_index(),on=["t0","state"]); X["day"]=X.t0+pd.Timedelta(days=1)
    return X[X["last"].notna()&X.c1.notna()].reset_index(drop=True)
def cols(blocks): return [c for b in blocks for c in BLOCKS[b]]
HK=dict(max_iter=250,learning_rate=.04,max_leaf_nodes=15,min_samples_leaf=80,l2_regularization=5,random_state=0)
class Model:
    """Mean from trees plus ridge, spread from trees, shape from past standardized misses."""
    def __init__(s,blocks=tuple(BLOCKS)): s.c=cols(blocks)
    def _mean_fit(s,T):
        w=1/T.scale; y=T.y.clip(-25,25)*w
        s.tr=H(**HK).fit(T[s.c],y); s.st=sorted(T.state.unique()); s.med=T[s.c].median()
        Z=T[s.c].fillna(s.med); s.mu,s.sd=Z.mean(),Z.std()+1e-9; s.rg=Ridge(50).fit((Z-s.mu)/s.sd*w.values[:,None],y); return s
    def _mean(s,T):
        w=(1/T.scale).values; Z=((T[s.c].fillna(s.med)-s.mu)/s.sd)*w[:,None]
        return (.6*s.tr.predict(T[s.c])+.4*s.rg.predict(Z))/w
    def fit(s,T):
        T=T[T.y.notna()&T.scale.notna()].sort_values("day"); d=T.day.unique(); k=np.array_split(d,5); res=[]
        for i in range(1,5):                                          # honest misses: always fitted on earlier days
            a=Model.__new__(Model); a.c=s.c; a._mean_fit(T[T.day<k[i][0]]); v=T[T.day.isin(k[i])]; res.append(v.assign(e=v.y-a._mean(v)))
        r=pd.concat(res); s.sg=H(**{**HK,"max_iter":150}).fit(r[s.c],np.log(r.e.abs()+.05)-np.log(r.scale))
        z=(r.e/s._spread(r)).clip(-25,25).values; s.z=np.sort(z)[::max(1,len(z)//4000)]; s._mean_fit(T); return s
    def _spread(s,T): return np.exp(s.sg.predict(T[s.c]))*T.scale.values
    def predict(s,T): return s._mean(T),s._spread(T)
    def above(s,mean,spread,cents):
        """P(change > cents)."""
        q=(np.asarray(cents)-mean)/spread; return np.clip(1-(np.searchsorted(s.z,q,side="right")+.5)/(len(s.z)+1),.001,.999)
