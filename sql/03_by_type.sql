-- Today's results by type of car, and how often an export offer went unused
SELECT segment, count(*) AS cars, round(avg(gross_profit)) AS profit_per_car, round(avg(weeks_held), 1) AS weeks_held,
       round(avg((channel = 'Wholesale')::INT), 3) AS share_never_sold, round(avg((export_offer > market_value * 0.95)::INT), 3) AS share_with_strong_export_offer
FROM sales_history GROUP BY segment ORDER BY profit_per_car DESC;
