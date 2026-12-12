-- Subscription boxes by ownership-transfer month, including next month (for the styling-fee deferral).
SELECT
  box_id,
  DATE(ownership_transfer_date)                AS ownership_transfer_date,
  items_in_box,
  styling_fee_charged,
  keep_charge,
  subsequent_charges,
  styling_fee_charged + keep_charge + subsequent_charges AS net_amount_charged,
  cogs,
  styling_fee_charged_before_month_end
FROM `${PROJECT}.${DATASET}.box_orders`
WHERE DATE_TRUNC(DATE(ownership_transfer_date), MONTH)
      BETWEEN DATE_SUB(@close_month, INTERVAL 12 MONTH) AND DATE_ADD(@close_month, INTERVAL 1 MONTH);
