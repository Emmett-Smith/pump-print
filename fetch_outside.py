"""Futures (Yahoo Finance), weekly fuel reports (EIA), and the list of archived AAA pages (Internet Archive)."""
import os, urllib.request
os.makedirs("data/raw/aaa",exist_ok=True)
def save(url,path):
    r=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}); open(path,"wb").write(urllib.request.urlopen(r,timeout=90).read()); print(path)
for s in("RB","HO","CL","BZ","ZC"): save(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}=F?period1=1577836800&period2=1798200000&interval=1d",f"data/raw/y_{s}.json")
for w in("WGTSTUS1","WGFUPUS2","WPULEUS3"): save(f"https://www.eia.gov/dnav/pet/hist_xls/{w}w.xls",f"data/raw/eia_{w}.xls")
save("https://web.archive.org/cdx/search/cdx?url=gasprices.aaa.com/state-gas-price-averages/&output=text&fl=timestamp,statuscode,digest&collapse=timestamp:8&from=2020","data/raw/cdx.txt")
