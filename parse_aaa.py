"""Archived AAA pages -> one tidy table: day, state, regular, mid, premium, diesel."""
import glob, gzip, re, datetime as D
import pandas as pd
ROW=re.compile(r'\?state=([A-Z]{2})">.*?</a>(.*?)</tr>',re.S); PX=re.compile(r'\$\s*([0-9]+\.[0-9]+)'); DAY=re.compile(r'[Pp]rice as of\s*([0-9]+/[0-9]+/[0-9]+)')
def parse(h):
    d=DAY.search(h)
    if not d: return []
    m,dd,y=map(int,d.group(1).split("/")); y+=2000 if y<100 else 0
    out=[]
    for st,rest in ROW.findall(h):
        p=PX.findall(rest)
        if len(p)>=4: out.append((D.date(y,m,dd).isoformat(),st,*map(float,p[:4])))
    return out
if __name__=="__main__":
    rows,bad=[],[]
    for f in sorted(glob.glob("data/raw/aaa/*.html.gz")):
        r=parse(gzip.open(f,"rt",errors="replace").read())
        if len(r)<50: bad.append((f[-22:-8],len(r)))
        rows+=r
    a=pd.DataFrame(rows,columns="day state regular mid premium diesel".split()).drop_duplicates(["day","state"],keep="first").sort_values(["day","state"])
    a.to_csv("data/aaa_state_daily.csv.gz",index=False)
    print(len(a),a.day.nunique(),a.day.min(),a.day.max(),"unparsed pages",bad[:5],len(bad))
