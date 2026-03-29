-- This test FAILS if any negative prices exist
-- dbt expects 0 rows returned = test passes
SELECT
    symbol,
    price_date,
    close_price
FROM {{ ref('stg_prices') }}
WHERE close_price < 0
   OR open_price  < 0
   OR high_price  < 0
   OR low_price   < 0