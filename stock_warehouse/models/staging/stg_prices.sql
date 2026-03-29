SELECT
    symbol,
    price_date,
    open_price,
    close_price,
    high_price,
    low_price,
    volume,
    close_price - open_price                    AS price_change,
    ROUND((close_price - open_price) / NULLIF(open_price, 0) * 100, 2) AS pct_change,
    high_price - low_price                      AS daily_range
FROM public.fact_stock_prices