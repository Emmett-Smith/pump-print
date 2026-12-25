"""Outside data, each stamped with the first day a forecaster could have used it."""
import json, warnings
import pandas as pd
warnings.filterwarnings("ignore")
def futures():
    out={}
    for s in ("RB","HO","CL","BZ","ZC"):
        r=json.load(open(f"data/raw/y_{s}.json"))["chart"]["result"][0]
        i=pd.to_datetime(r["timestamp"],unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
        x=pd.Series(r["indicators"]["quote"][0]["close"],i,dtype=float)
        out[s]=x[~x.index.duplicated(keep="last")]
    f=pd.DataFrame(out).sort_index(); f=f[f.index.dayofweek<5].ffill()
    f["ZC"]/=100
    return f
def eia():
    """Weekly Petroleum Status Report. The week ends Friday; the report is out the next Wednesday, Thursday after a holiday.
    Stamped as usable from Friday, one week after the week it describes."""
    c={"WGTSTUS1":"stocks","WGFUPUS2":"demand","WPULEUS3":"util"}; out=[]
    for k,n in c.items():
        d=pd.read_excel(f"data/raw/eia_{k}.xls",sheet_name="Data 1",skiprows=2); d.columns=["w",n]
        out.append(d.set_index("w")[n])
    e=pd.concat(out,axis=1).dropna(); e.index=pd.to_datetime(e.index).normalize()+pd.Timedelta(days=7)
    return e[e.index>="2019-06-01"]
if __name__=="__main__":
    print(futures().tail(3)); print(eia().tail(3))
