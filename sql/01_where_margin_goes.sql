-- Average dollars per car: from the profit expected when we bought it to the profit we kept
SELECT round(avg(market_value - paid - recon_estimate)) AS expected_when_bought,
       round(avg(recon_estimate - recon_actual)) AS repairs_over_estimate,
       round(avg(CASE WHEN channel = 'Retail' THEN amount_received - market_value ELSE 0 END)) AS value_lost_and_price_cuts,
       round(avg(CASE WHEN channel = 'Wholesale' THEN amount_received - market_value ELSE 0 END)) AS wholesaled_after_13_weeks,
       round(avg(-95 * weeks_held)) AS cost_of_holding,
       round(avg(gross_profit)) AS profit_kept
FROM sales_history;
