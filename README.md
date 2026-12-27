# CrisisMaii: Market Risk & Crisis Stress Testing for a Multi-Asset Portfolio

![CrisisMaii cover: a magnifying glass over a falling price chart, surrounded by gold bars, a Thai temple, a US skyscraper, a bond certificate and a dollar coin](CrisisMaii_CoverPage.png)

If a past crisis happened again, would this portfolio survive?

CrisisMaii takes a hypothetical THB 100M portfolio of Thai stocks, US stocks, US bonds, gold and US dollars, and estimates how much it could lose. "Maii" comes from the Thai question word "ไหม".

> **Status:** project skeleton. No results yet. See [PROGRESS.md](PROGRESS.md).

## Project Workflow

| Phase | Notebooks | Question |
|---|---|---|
| 1. Core | [Step 01: Data Acquisition & Alignment](notebooks/01_data.ipynb)<br>[Step 02: Portfolio Construction in THB](notebooks/02_portfolio.ipynb)<br>[Step 03: Value at Risk & Expected Shortfall](notebooks/03_var_models.ipynb)<br>[Step 05: Historical Crisis Replay](notebooks/05_historical_crisis.ipynb) | How much could it lose on a bad day, and in a crisis? |
| 2. Validation | [Step 04: VaR Backtesting](notebooks/04_backtest.ipynb)<br>[Step 07: Correlation in a Crisis](notebooks/07_correlation.ipynb) | Can those numbers be trusted? |
| 3. Recommendation | [Step 06: Custom Scenarios](notebooks/06_custom_scenarios.ipynb)<br>[Step 08: FX Hedging & Recommendation](notebooks/08_hedging.ipynb) | What should the fund change? |
| Extra | [Step 09: What If: Bitcoin](notebooks/09_bitcoin.ipynb) | Would a little bitcoin change the risk? |

Each notebook opens with a workflow diagram and includes a visual example for every numbered section.

## Structure

```text
data/        downloaded prices and processed files (not in Git)
notebooks/   analysis, one step per notebook
src/         assumptions (config.py) and functions reused across notebooks
tests/       checks against hand-calculated values
docs/        assumptions, references, images
output/      Excel risk report
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Then run the notebooks in the order shown above. The [coding guide](docs/coding_guide.md) (Thai) has the core code and check values for each one.

## Data

Yahoo Finance (`TDEX.BK`, `SPY`, `IEF`, `GLD`, and `BTC-USD` for notebook 09) and ECB euro reference rates for USD/THB. Prices are not included in this repository; notebooks 01 and 09 download them. See [assumptions](docs/assumptions.md).

The portfolio is hypothetical. This project is for educational purposes only and is not investment advice.
