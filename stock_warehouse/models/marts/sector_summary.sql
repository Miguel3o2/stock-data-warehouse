WITH latest_prices AS (
    SELECT
        symbol,
        close_price,
        pct_change,
        price_date,
        ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY price_date DESC) AS rn
    FROM {{ ref('stg_prices') }}
),
current AS (
    SELECT * FROM latest_prices WHERE rn = 1
)
SELECT
    c.sector,
    COUNT(DISTINCT p.symbol)        AS stock_count,
    ROUND(AVG(p.close_price), 2)    AS avg_price,
    ROUND(AVG(p.pct_change), 2)     AS avg_daily_change,
    SUM(p.close_price)              AS total_price_sum,
    MAX(p.close_price)              AS highest_stock,
    MIN(p.close_price)              AS lowest_stock
FROM current p
JOIN {{ ref('stg_companies') }} c
    ON p.symbol = c.symbol
    AND c.is_current = TRUE
GROUP BY c.sector
ORDER BY avg_daily_change DESC