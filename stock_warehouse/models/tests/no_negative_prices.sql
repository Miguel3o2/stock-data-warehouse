SELECT
    symbol,
    price_date,
    close_price
FROM {{ ref('stg_prices') }}
WHERE close_price < 0
   OR open_price  < 0
   OR high_price  < 0
   OR low_price   < 0