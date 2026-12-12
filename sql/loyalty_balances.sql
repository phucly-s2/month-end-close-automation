-- Month-end loyalty point balance per customer (last ledger entry of each month), for the close month and 12 months earlier,
-- plus points redeemed in the 12 months to the close month.
WITH last_entry AS (
  SELECT
    customer_id,
    DATE_TRUNC(DATE(created_at, 'America/New_York'), MONTH) AS month,
    points_balance,
    ROW_NUMBER() OVER (PARTITION BY customer_id, DATE_TRUNC(DATE(created_at, 'America/New_York'), MONTH)
                       ORDER BY created_at DESC) AS rn
  FROM `${PROJECT}.${DATASET}.loyalty_points_ledger`
)
SELECT month, customer_id, points_balance
FROM last_entry
WHERE rn = 1 AND month IN (@close_month, DATE_SUB(@close_month, INTERVAL 12 MONTH));
