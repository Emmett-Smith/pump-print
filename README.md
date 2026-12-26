# Pump print: public data against the betting market on tomorrow's gas price

**[Open it in your browser](https://emmett-smith.github.io/pump-print/web/)**. Nothing to install. The day-by-day price replay is left out there because the market does not allow its prices to be republished.

From Aug 24 to Nov 14, 2026, Kalshi listed daily bets on each state's average gas price. This project forecasts the same number from public price history and scores both, hour by hour, on a month held back until the end.

**The main test failed.** At noon the day before, adding the model to the market lowered the error by 6%, but the 95% range includes zero. Practice trades lost money.

![Error by hour, by week, and a replay of one day](screenshots/full.png)

## Results, Oct 15 to Nov 14 (1,485 state-days, 31 days)

Log loss, lower is better. Ranges resample whole days.

| Day before, at | Yesterday's price | Model | Market | Combined | Combined minus market |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 AM | 0.519 | 0.247 | 0.260 | 0.218 | **-0.042** (-0.074 to -0.013) |
| **Noon (main test)** | 0.519 | 0.247 | 0.199 | 0.187 | -0.011 (-0.030 to +0.006) |
| 3 PM | 0.519 | 0.247 | 0.154 | 0.145 | -0.009 (-0.020 to +0.003) |
| 6 PM | 0.519 | 0.247 | 0.120 | 0.112 | -0.008 (-0.017 to +0.001) |
| 9 PM | 0.519 | 0.247 | 0.098 | 0.093 | -0.005 (-0.013 to +0.002) |

- **The model alone** ties the market at 10 AM and is clearly behind it from noon on. Its typical miss is 0.5 cents. Yesterday's price misses by 1.5, the market by 0.6 at 10 AM and 0.3 at 9 PM.
- **The market caught up.** On the last third of the fitting period (Sep 28 to Oct 14), adding the model cut the noon error by 35%. In the test month that fell to 6%.
- **No profit.** Trades on the combined forecast lost 2 to 9 cents a contract on average, clearly so at 6 and 9 PM.

The 10 AM result is one of four secondary checks, so treat it as a lead and not a finding.

## How it works

1. **Prices.** About 1,800 archived copies of AAA's page give every state's daily average back to 2020. Where Kalshi's official settlement exists for the same day, all 1,975 match exactly, so settlements fill the days the archive missed.
2. **Model.** Boosted trees plus ridge regression predict the next day's change from the state's own trend, neighboring states, premium and diesel, gasoline, heating oil, crude and corn futures, and weekly fuel reports. A second model predicts how uncertain that is. Both were fitted only on days before the bets existed.
3. **Market odds.** Hourly bids and asks on the 8 strikes nearest the last price, about 51,000 contracts downloaded. Four ways of reading a thin book were compared on the fitting period and the best one kept.
4. **Blend.** A logistic mix of the market, the model, and what other states' markets imply at that moment.

The rules were written first in [PROTOCOL.md](PROTOCOL.md), and the test ran once.

The price and quote files are not in this repository, since AAA and Kalshi own them. The commands below download them and build the page.

## Limits

- One test month in markets I found listed only through Nov 14. States were added gradually until early October.
- Quotes have no sizes, so capacity is unknown. Fills use the next hour's displayed price, and only when something traded that hour.
- Traders can check live pump prices. This model can't, which probably explains the evening gap.
- The archive has few pages from winter 2025-26, so that winter is thin in the training data.
- Related work: [PredictionScout](https://predictionscout.com/research/state-gas-price-prediction-markets/) scored ten states at 6 PM, and [Duggirala (2026)](https://doi.org/10.2139/ssrn.7805402) studied the national price.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python fetch_outside.py && .venv/bin/python fetch_markets.py
.venv/bin/python fetch_aaa.py 8 && .venv/bin/python fetch_candles.py   # several hours, paced and resumable
.venv/bin/python parse_aaa.py && .venv/bin/python evaluate.py fit && .venv/bin/python evaluate.py test
.venv/bin/python describe.py && .venv/bin/python build_web.py          # then open web/index.html
.venv/bin/python -m unittest tests.test_all
```

Set `OMP_NUM_THREADS=2` on a busy laptop. Built with AI assistance. Research only: no bets were placed.
