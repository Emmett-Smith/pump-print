"""Does the price-history model beat simple rules before the markets existed? Fitted before Jan 1, 2026; scored to Aug 23, 2026."""
import sys, numpy as np, pandas as pd
from history import *
X=frame(pd.read_csv("data/aaa_state_daily.csv.gz")); X=X[X.y.notna()&X.scale.notna()]
sp=sys.argv[1] if len(sys.argv)>1 else "2026-01-01"
T,V=X[X.day<sp],X[(X.day>=sp)&(X.day<CUT)]
print(len(T),T.day.nunique(),len(V),V.day.nunique())
V=V.copy(); V["no change"]=0.; b=(T.c1*T.y).sum()/(T.c1**2).sum(); V["repeat yesterday's move"]=b*V.c1.fillna(0)
for i in range(1,len(BLOCKS)+1):
    bl=list(BLOCKS)[:i]; m=Model(bl)._mean_fit(T); V["+"+bl[-1]]=m._mean(V)
for c in list(V.columns)[list(V.columns).index("no change"):]: print(f"{c:26s} mean miss {(V.y-V[c]).abs().mean():.3f}c  median {(V.y-V[c]).abs().median():.3f}c  rmse {((V.y-V[c])**2).mean()**.5:.3f}")
