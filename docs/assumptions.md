# Assumptions, Limitations and References

Values live in [src/config.py](../src/config.py). This page records the reasons.

## Decisions

| # | Decision | Starting point | Status |
|---|---|---|---|
| D1 | Portfolio weights | Thai stocks 35%, US stocks 25%, US bonds 25%, gold 10%, USD cash 5% | Proposed |
| D2 | Holiday alignment | To decide in notebook 01 | Open |
| D3 | Rebalancing | To decide in notebook 02 | Open |
| D4 | VaR confidence and window | 99%, 250 trading days | Proposed |
| D5 | Crisis windows | See `CRISES` in `src/config.py` | Proposed |
| D6 | Interest rate sources for the FX forward | BOT and FRED | Not verified |
| D7 | USD/THB source | ECB reference rates (THB per EUR divided by USD per EUR) instead of `THB=X` | Proposed |
| D8 | Bitcoin in notebook 09 | 0%, 5% and 10%, taken evenly from the other assets | Proposed |

## Known limitations

- `TDEX.BK` starts on 2 January 2008, so the time before the 2008 crisis is missing. With a 250-day window, VaR cannot be backtested during most of 2008.
- Yahoo `THB=X` is too noisy from 2008 to 2016. In 2013 its annual volatility is about 18%, against about 6% from ECB rates. From 2017 the two sources broadly agree.
- US markets close after Thailand, so same-day correlations between them are understated.
- US bonds stand in for Thai bonds, whose price history is hard to find for free.
- USD cash earns only the currency return; interest is ignored.
- Yahoo `BTC-USD` starts on 17 September 2014, so notebook 09 cannot test the 2008 crisis.

## References to read before citing

- J.P. Morgan (1996), *RiskMetrics Technical Document*: VaR
- Kupiec (1995): VaR backtest
- Basel Committee (1996): traffic light backtest
- Longin & Solnik (2001), *Extreme Correlation of International Equity Markets*
- Hull, *Options, Futures, and Other Derivatives*: FX forwards
