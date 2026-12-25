import sys, unittest; sys.path.insert(0,".")
import numpy as np, pandas as pd
import history, market
from parse_aaa import parse
from evaluate import fee, boot
def fake(n=80,seed=0):
    r=np.random.default_rng(seed); d=pd.date_range("2025-01-01",periods=n); out=[]
    for s in("OH","IN","KY","MI","PA","WV"):
        p=3+np.cumsum(r.normal(0,.01,n)); out.append(pd.DataFrame({"day":d.strftime("%Y-%m-%d"),"state":s,"regular":p,"mid":p+.4,"premium":p+.8,"diesel":p+1}))
    return pd.concat(out)
class T(unittest.TestCase):
    def test_no_future_in_features(self):
        a=fake(); b=a.copy(); cut="2025-03-01"; b.loc[b.day>cut,["regular","premium","diesel"]]+=5
        c=history.cols(history.BLOCKS); f=lambda x:(lambda z:z[z.t0<=cut].sort_values(["t0","state"])[c].reset_index(drop=True))(history.frame(x)); pd.testing.assert_frame_equal(f(a),f(b))
    def test_futures_are_two_days_old(self):
        X=history.frame(fake()); F=history.futures().RB*100; F=F.reindex(pd.date_range(F.index.min(),F.index.max())).ffill(); r=X[X.day==pd.Timestamp("2025-02-20")].iloc[0]
        self.assertAlmostEqual(r.RB1,F["2025-02-18"]-F["2025-02-17"],places=6)
    def test_target_is_next_day_change(self):
        a=fake(); X=history.frame(a); r=X[(X.state=="OH")&(X.day==pd.Timestamp("2025-02-10"))].iloc[0]; p=a[a.state=="OH"].set_index("day").regular
        self.assertAlmostEqual(r.y,100*(p["2025-02-10"]-p["2025-02-09"]),places=6)
    def test_page_parser(self):
        h='<p>Price as of 9/8/26</p><tr><td><a href="https://gasprices.aaa.com?state=OH">Ohio </a></td><td>$3.9069 </td><td>$4.1</td><td>$4.9</td><td>$5.2</td></tr>'
        self.assertEqual(parse(h),[("2026-09-08","OH",3.9069,4.1,4.9,5.2)])
    def test_ladder_reading_is_a_probability_curve(self):
        k=3+np.arange(8)*.005; q=pd.DataFrame({"state":"OH","day":pd.Timestamp("2026-10-01"),"hour":12,"k":k,"prev":3.02,"bid":[.9,.8,.85,.5,.4,.45,.1,.02],"ask":[.99,.95,.9,.7,.6,.5,.3,.1],"last":np.nan,"last_age":np.nan})
        r=market.read(q); self.assertTrue((np.diff(r.iso)<=1e-9).all()); self.assertTrue((np.diff(r.par)<=1e-9).all()); self.assertTrue(r.iso.between(0,1).all())
    def test_clock_uses_new_york_time(self):
        self.assertEqual(market.ts(pd.Timestamp("2026-11-02"),12)-market.ts(pd.Timestamp("2026-10-31"),12),2*86400+3600)
    def test_fee(self):
        np.testing.assert_allclose(fee(np.array([.5,.1,.01])),[.02,.01,.01])
    def test_interval_resamples_days(self):
        d=np.repeat(np.arange(4),100); v=np.repeat([1.,1.,-1.,-1.],100); m,lo,hi=boot(d,v); self.assertAlmostEqual(m,0); self.assertLess(lo,-.4); self.assertGreater(hi,.4)
if __name__=="__main__": unittest.main()
