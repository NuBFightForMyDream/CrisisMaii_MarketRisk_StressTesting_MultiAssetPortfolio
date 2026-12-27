"""Every project assumption lives here, so notebooks never hard-code one."""
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
OUTPUT_DIR = PROJECT_DIR / "output"

PORTFOLIO_VALUE_THB = 100_000_000  # hypothetical

# Proposed starting weights. Confirm them in notebook 02.
WEIGHTS = {
    "thai_equity": 0.35,
    "us_equity": 0.25,
    "us_bond": 0.25,
    "gold": 0.10,
    "usd_cash": 0.05,
}

# Yahoo Finance tickers. usd_cash has no ticker: its THB return is the USD/THB return.
TICKERS = {
    "thai_equity": "TDEX.BK",
    "us_equity": "SPY",
    "us_bond": "IEF",
    "gold": "GLD",
}
FX_TICKER = "THB=X"  # THB per 1 USD; only for comparison with ECB rates
USD_ASSETS = ["us_equity", "us_bond", "gold", "usd_cash"]

START_DATE = "2008-01-01"  # TDEX.BK starts on 2008-01-02
END_DATE = "2026-12-25"  # not included, so the last day is 2026-12-24

# Only for notebook 09. Bitcoin prices start on 2014-09-17, so it stays out of WEIGHTS.
BITCOIN_TICKER = "BTC-USD"
BITCOIN_SHARES = [0.0, 0.05, 0.10]

CONFIDENCE = 0.99
VAR_WINDOW = 250  # trading days

# Proposed windows. Confirm them against the data in notebook 05.
CRISES = {
    "2008 financial crisis": ("2008-09-01", "2008-11-30"),
    "COVID-19": ("2020-02-20", "2020-03-23"),
    "2022 rate hikes": ("2022-01-03", "2022-10-31"),
}
