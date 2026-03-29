import pandas as pd
import yfinance as yf
import psycopg2
from datetime import datetime

DB = {
    "host": "localhost",
    "dbname": "postgres",
    "user": "postgres",
    "password": "5157776",
    "port": 5432
}

SYMBOLS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
    "META", "TSLA", "JPM", "JNJ", "V",
    "WMT", "XOM", "UNH", "MA", "PG"
]

# ── EXTRACT ──────────────────────────────────────────
def extract_companies():
    df = pd.read_csv("sp500_companies.csv")
    print(f"Extracted {len(df)} companies from CSV")
    return df

def extract_prices(symbols, period="30d"):
    data = yf.download(symbols, period=period, interval="1d", auto_adjust=True)
    print(f"Extracted price data — shape: {data.shape}")
    return data

# ── TRANSFORM ────────────────────────────────────────
def transform_companies(df):
    df = df.rename(columns={
        "Symbol":           "symbol",
        "Security":         "security",
        "GICS Sector":      "sector",
        "GICS Sub-Industry":"sub_industry",
        "Headquarters":     "headquarters"
    })
    df = df.dropna(subset=["symbol"])
    print(f"Transformed {len(df)} companies")
    return df

def transform_prices(data, symbols):
    rows = []
    for symbol in symbols:
        try:
            df = data["Close"][symbol].reset_index()
            df.columns = ["price_date", "close_price"]
            df["symbol"] = symbol
            df["open_price"]  = data["Open"][symbol].values
            df["high_price"]  = data["High"][symbol].values
            df["low_price"]   = data["Low"][symbol].values
            df["volume"]      = data["Volume"][symbol].values
            df = df.dropna(subset=["close_price"])
            rows.append(df)
        except Exception as e:
            print(f"Skipping {symbol}: {e}")
    result = pd.concat(rows)
    print(f"Transformed {len(result)} price rows")
    return result

# ── LOAD ─────────────────────────────────────────────
def load_companies(df):
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()
    for _, row in df.iterrows():
        cur.execute("""
            SELECT COUNT(*) FROM dim_companies
            WHERE symbol = %s AND is_current = TRUE
        """, (row["symbol"],))
        exists = cur.fetchone()[0]
        if exists == 0:
            cur.execute("""
                INSERT INTO dim_companies
                    (symbol, security, sector, sub_industry, headquarters,
                     effective_from, effective_to, is_current)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (row["symbol"], row["security"], row["sector"],
                  row["sub_industry"], row["headquarters"],
                  date.today(), date(9999, 12, 31), True))
    conn.commit()
    cur.close()
    conn.close()
    print(f"Companies load complete")

def get_latest_date():
    """Find the most recent price date already in the database"""
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()
    cur.execute("SELECT MAX(price_date) FROM fact_stock_prices")
    result = cur.fetchone()[0]
    cur.close()
    conn.close()
    if result:
        print(f"Latest date in database: {result}")
        return result
    else:
        print("No data found — full load")
        return None

def load_prices(df):
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()
    count = 0
    for _, row in df.iterrows():
        cur.execute("""
            INSERT INTO fact_stock_prices
                (symbol, price_date, open_price, high_price,
                 low_price, close_price, volume)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (symbol, price_date) DO NOTHING
        """, (row["symbol"], row["price_date"], row["open_price"],
              row["high_price"], row["low_price"],
              row["close_price"], int(row["volume"])))
        count += 1
    conn.commit()
    cur.close()
    conn.close()
    print(f"Loaded {count} price rows")

# ── RUN ───────────────────────────────────────────────
companies_raw   = extract_companies()
prices_raw      = extract_prices(SYMBOLS, period="30d")

companies_clean = transform_companies(companies_raw)
prices_clean    = transform_prices(prices_raw, SYMBOLS)

load_companies(companies_clean)
load_prices(prices_clean)

# ── RUN ───────────────────────────────────────────────
companies_raw = extract_companies()
companies_clean = transform_companies(companies_raw)
load_companies(companies_clean)

# incremental price loading
latest_date = get_latest_date()

if latest_date is None:
    # first time — load 30 days
    prices_raw = extract_prices(SYMBOLS, period="30d")
else:
    # incremental — load only last 5 days, new ones will be inserted
    # ON CONFLICT DO NOTHING handles any overlap
    prices_raw = extract_prices(SYMBOLS, period="5d")
    print(f"Incremental load — fetching last 5 days only")

prices_clean = transform_prices(prices_raw, SYMBOLS)
load_prices(prices_clean)
print("Pipeline complete.")