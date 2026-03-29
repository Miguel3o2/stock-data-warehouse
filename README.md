# Stock Data Warehouse

Production-grade data warehouse pipeline that extracts live stock prices from Yahoo Finance, combines them with S&P 500 company metadata, and builds a full analytical warehouse using PostgreSQL and dbt — with SCD Type 2 historical tracking and incremental loading.

## Architecture
```
Yahoo Finance API (live prices)
        +
S&P 500 Companies CSV (metadata)
        ↓
Python Pipeline (extract + transform + load)
        ↓
PostgreSQL (fact_stock_prices + dim_companies)
        ↓
dbt (staging → marts)
        ↓
stock_performance | sector_summary | top_movers
```

## Tech Stack

- Python (yfinance, pandas, psycopg2)
- PostgreSQL
- dbt

## Key Concepts Implemented

**SCD Type 2** — dim_companies tracks full history of sector and metadata changes. Old records are closed with an end date, new records inserted. No history is ever lost.

**Incremental Loading** — pipeline detects the latest date already loaded and fetches only new data. dbt incremental model appends only new rows on each run.

**dbt Tests** — 15 automated data quality tests including uniqueness, not_null, accepted_values, and custom SQL tests for negative prices.

## Data Model

**Fact Table**
- fact_stock_prices — daily OHLCV prices for 15 S&P 500 stocks

**Dimension Table**
- dim_companies — company metadata with SCD Type 2 history tracking

## dbt Models

- stg_prices — cleaned prices with daily change % and range
- stg_companies — cleaned company dimension
- stock_performance — price history with 7d/14d moving averages and volatility (incremental)
- sector_summary — sector level aggregations with average daily change
- top_movers — daily top 3 gainers and losers with status flags

## How to Run

1. Install dependencies: pip install yfinance pandas psycopg2-binary
2. Create PostgreSQL tables using schemas in pipeline files
3. First run — full 30 day load:
   python stock_pipeline.py
4. Subsequent runs — incremental:
   python stock_pipeline.py
5. Apply SCD2 changes:
   python scd_pipeline.py
6. Run dbt:
   cd stock_warehouse && dbt run && dbt test

## Sample Output

**top_movers (March 26 2026)**
- TOP GAINERS: XOM +0.82%, V +0.45%, AAPL +0.31%
- TOP LOSERS: META -6.01%, NVDA -2.80%, TSLA -2.55%
