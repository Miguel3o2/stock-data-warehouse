WITH latest AS (
    SELECT
        symbol,
        close_price,
        pct_change,
        price_date,
        ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY price_date DESC) AS rn
    FROM {{ ref('stg_prices') }}
),
ranked AS (
    SELECT
        l.symbol,
        c.security,
        c.sector,
        l.close_price,
        l.pct_change,
        l.price_date,
        RANK() OVER (ORDER BY l.pct_change DESC) AS gainer_rank,
        RANK() OVER (ORDER BY l.pct_change ASC)  AS loser_rank
    FROM latest l
    JOIN {{ ref('stg_companies') }} c
        ON l.symbol = c.symbol
        AND c.is_current = TRUE
    WHERE l.rn = 1
)
SELECT
    symbol,
    security,
    sector,
    close_price,
    pct_change,
    price_date,
    CASE
        WHEN gainer_rank <= 3 THEN 'TOP GAINER'
        WHEN loser_rank  <= 3 THEN 'TOP LOSER'
        ELSE 'NEUTRAL'
    END AS mover_status
FROM ranked
ORDER BY pct_change DESC