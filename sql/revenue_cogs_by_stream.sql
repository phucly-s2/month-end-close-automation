-- Revenue and COGS by stream and month, last 13 months up to the close month (@close_month = first day of month).
SELECT DATE_TRUNC(DATE(ship_date), MONTH) AS month, 'web_orders' AS stream, SUM(revenue) AS revenue, SUM(cogs) AS cogs
FROM `${PROJECT}.${DATASET}.web_orders`
WHERE DATE_TRUNC(DATE(ship_date), MONTH) BETWEEN DATE_SUB(@close_month, INTERVAL 12 MONTH) AND @close_month
GROUP BY 1, 2
UNION ALL
SELECT DATE_TRUNC(DATE(ship_date), MONTH), 'subscription_addons', SUM(revenue), SUM(cogs)
FROM `${PROJECT}.${DATASET}.addon_orders`
WHERE DATE_TRUNC(DATE(ship_date), MONTH) BETWEEN DATE_SUB(@close_month, INTERVAL 12 MONTH) AND @close_month
GROUP BY 1, 2;
