# Protocol, written before any forecast was scored (Dec 24, 2026)

**Question.** Kalshi listed a daily "will the average price of regular be above $X tomorrow" ladder for the 50 states from Aug 24 to Nov 14, 2026. Is each state's market a better forecast than a model built from public price history, when in the day does that change, and does anything public still add to the market price?

**Already known, by others.** At 6 PM ET the market's median missed by about 0.3 cents in ten states ([PredictionScout](https://predictionscout.com/research/state-gas-price-prediction-markets/)). For the national price, the market beat pass-through models three to seven days out and acts as a nowcast one day out ([Duggirala 2026](https://doi.org/10.2139/ssrn.7805402)). So I expect the market to win in the evening.

**Outcome.** AAA's official state average for day *d*, as Kalshi settled it.

**Snapshots.** 10 AM, noon, 3 PM, 6 PM and 9 PM Eastern on day *d*-1. The market opens at 8 or 9 AM ET and closes at midnight. AAA's *d*-1 number is already public. Futures settlements are used only up to *d*-2.

**Contracts scored.** For each state-day, the 8 strikes nearest AAA's *d*-1 price that were listed by the snapshot. This choice never looks at the outcome. Each state-day counts once (the mean over its contracts).

**Splits by date.**
- Price-history model: fitted on archived AAA pages before Aug 24, 2026.
- Everything that reads market prices: fitted on Aug 24 to Oct 14.
- Test: Oct 15 to Nov 14, about 31 days in 50 states. Not looked at while choosing a method.

**Forecasts.**
1. Market: from bids and asks. Several ways of reading a wide, thin book are compared on the fitting period, and the best one is kept, so the model faces the strongest version.
2. Price history: AAA lags in every state, neighbors, premium and diesel, futures, corn, weekly fuel stocks.
3. Combined: logistic stack of 1, 2 and what the *other* states' markets are implying at that moment.

**Main test, one only.** At noon, does the combined forecast have a lower log loss than the market forecast alone (after the market gets the same logistic recalibration)? Yes only if the 95% interval, resampling whole days, is entirely below zero. Other hours are secondary.

**Money check.** Signal at the snapshot, filled at the *next* hour's displayed ask (or 1 - bid), Kalshi's taker fee, at most one contract per state-day, only when the expected gain is over 3 cents. It counts only if that hour also had real trades. Called an edge only if the 95% day-resampled interval is above zero.

**Limits set in advance.** One 31-day test month is one market regime. Displayed sizes are not recorded, so capacity is unknown. Paper only.
