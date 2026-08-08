SELECT
    platform,
    category,
    region,
    count(*) AS event_count
FROM marts.events_labeled
GROUP BY platform, category, region
ORDER BY platform, category, region;

SELECT
    date_trunc('day', event_ts) AS event_day,
    platform,
    count(*) AS event_count
FROM marts.events_labeled
GROUP BY 1, 2
ORDER BY 1, 2;

SELECT
    platform,
    category,
    sum(amount_usd) AS total_amount_usd,
    count(*) AS event_count
FROM marts.events_labeled
GROUP BY platform, category
ORDER BY platform, category;