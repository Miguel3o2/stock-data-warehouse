{{ config(materialized='incremental') }}

SELECT
    p.symbol,
    c.security,
    c.sector,
    p.price_date,
    p.close_price,
    p.pct_change,
    p.daily_range,
    ROUND(AVG(p.close_price) OVER (
        PARTITION BY p.symbol
        ORDER BY p.price_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS moving_avg_7d,
    ROUND(AVG(p.close_price) OVER (
        PARTITION BY p.symbol
        ORDER BY p.price_date
        ROWS BETWEEN 13 PRECEDING AND CURRENT ROW
    ), 2) AS moving_avg_14d,
    ROUND(STDDEV(p.close_price) OVER (
        PARTITION BY p.symbol
        ORDER BY p.price_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS volatility_7d
FROM {{ ref('stg_prices') }} p
LEFT JOIN {{ ref('stg_companies') }} c
    ON p.symbol = c.symbol
    AND c.is_current = TRUE

{% if is_incremental() %}
WHERE p.price_date > (SELECT MAX(price_date) FROM {{ this }})
{% endif %}

ORDER BY p.symbol, p.price_date