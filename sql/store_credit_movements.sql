-- Store credit ledger for the close month (in the company's reporting time zone).
SELECT DATE(created_at, 'America/New_York') AS created_date, customer_id, source, amount
FROM `${PROJECT}.${DATASET}.store_credit_ledger`
WHERE DATE_TRUNC(DATE(created_at, 'America/New_York'), MONTH) = @close_month;
