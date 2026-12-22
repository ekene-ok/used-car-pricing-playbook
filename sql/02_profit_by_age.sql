-- Profit by how long the car sat before it left
SELECT CASE WHEN weeks_held <= 2 THEN '1 to 2 weeks' WHEN weeks_held <= 4 THEN '3 to 4 weeks' WHEN weeks_held <= 8 THEN '5 to 8 weeks'
            WHEN channel = 'Retail' THEN '9 to 13 weeks' ELSE 'Never sold, wholesaled' END AS time_on_lot,
       count(*) AS cars, round(count(*) / sum(count(*)) OVER (), 3) AS share_of_cars,
       round(sum(weeks_held) / sum(sum(weeks_held)) OVER (), 3) AS share_of_spot_time,
       round(avg(gross_profit)) AS profit_per_car, round(sum(gross_profit)) AS total_profit
FROM sales_history GROUP BY 1 ORDER BY min(weeks_held) + CASE WHEN min(channel) = 'Wholesale' THEN 100 ELSE 0 END;
