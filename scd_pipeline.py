import pandas as pd
import psycopg2
from datetime import date

DB = {
    "host": "localhost",
    "dbname": "postgres",
    "user": "postgres",
    "password": "5157776",
    "port": 5432
}

def get_current_companies():
    """Get all current records from dim_companies"""
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()
    cur.execute("""
        SELECT symbol, security, sector, sub_industry, headquarters
        FROM dim_companies
        WHERE is_current = TRUE
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    df = pd.DataFrame(rows, columns=[
        "symbol", "security", "sector", "sub_industry", "headquarters"
    ])
    print(f"Found {len(df)} current records in warehouse")
    return df

def load_initial_companies(df):
    """First time load — insert all companies as current"""
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()
    today = date.today()

    for _, row in df.iterrows():
        cur.execute("""
            INSERT INTO dim_companies
                (symbol, security, sector, sub_industry, headquarters,
                 effective_from, effective_to, is_current)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (row["symbol"], row["security"], row["sector"],
              row["sub_industry"], row["headquarters"],
              today, date(9999, 12, 31), True))

    conn.commit()
    cur.close()
    conn.close()
    print(f"Loaded {len(df)} companies as initial records")

def apply_scd2(new_df):
    """
    Compare new data against current warehouse records.
    For any changes: close old record, insert new one.
    For new symbols: insert fresh record.
    """
    current_df = get_current_companies()
    today = date.today()
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()

    new_records = 0
    updated_records = 0

    for _, new_row in new_df.iterrows():
        symbol = new_row["symbol"]
        current = current_df[current_df["symbol"] == symbol]

        # completely new company
        if current.empty:
            cur.execute("""
                INSERT INTO dim_companies
                    (symbol, security, sector, sub_industry, headquarters,
                     effective_from, effective_to, is_current)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (new_row["symbol"], new_row["security"], new_row["sector"],
                  new_row["sub_industry"], new_row["headquarters"],
                  today, date(9999, 12, 31), True))
            new_records += 1

        else:
            current_row = current.iloc[0]

            # check if anything changed
            changed = (
                current_row["sector"]       != new_row["sector"] or
                current_row["sub_industry"] != new_row["sub_industry"] or
                current_row["headquarters"] != new_row["headquarters"]
            )

            if changed:
                # close the old record
                cur.execute("""
                    UPDATE dim_companies
                    SET effective_to = %s,
                        is_current   = FALSE
                    WHERE symbol = %s AND is_current = TRUE
                """, (today, symbol))

                # insert new current record
                cur.execute("""
                    INSERT INTO dim_companies
                        (symbol, security, sector, sub_industry, headquarters,
                         effective_from, effective_to, is_current)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (new_row["symbol"], new_row["security"], new_row["sector"],
                      new_row["sub_industry"], new_row["headquarters"],
                      today, date(9999, 12, 31), True))
                updated_records += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"SCD2 complete — {new_records} new, {updated_records} updated")

# ── RUN ───────────────────────────────────────────────
df = pd.read_csv("sp500_companies.csv")
df = df.rename(columns={
    "Symbol":            "symbol",
    "Security":          "security",
    "GICS Sector":       "sector",
    "GICS Sub-Industry": "sub_industry",
    "Headquarters":      "headquarters"
})

# check if table is empty — first time load
conn = psycopg2.connect(**DB)
cur = conn.cursor()
cur.execute("SELECT COUNT(*) FROM dim_companies")
count = cur.fetchone()[0]
cur.close()
conn.close()

if count == 0:
    print("First time load — inserting all companies")
    load_initial_companies(df)
else:
    print("Existing data found — running SCD2 check")
    apply_scd2(df)