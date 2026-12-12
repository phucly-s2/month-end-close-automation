SELECT DATE(created_at, 'America/New_York') AS created_date, channel, amount
FROM `${PROJECT}.${DATASET}.gift_card_sales`
WHERE DATE_TRUNC(DATE(created_at, 'America/New_York'), MONTH) BETWEEN DATE_SUB(@close_month, INTERVAL 12 MONTH) AND @close_month;
