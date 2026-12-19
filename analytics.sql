-- Business questions answered on the star schema

-- Q1. Does rain change the number of trips per day and the tips?
-- (tips are only recorded for credit-card payments, so we filter on payment_key = 1)
SELECT w.is_rainy,
       COUNT(DISTINCT f.pickup_date_key)                                AS days,
       COUNT(*)                                                         AS total_trips,
       ROUND(COUNT(*)::numeric / COUNT(DISTINCT f.pickup_date_key))     AS avg_trips_per_day,
       ROUND(AVG(f.tip_amount) FILTER (WHERE f.payment_key = 1), 2)     AS avg_tip_credit_card
FROM fact_trips f
JOIN dim_weather w ON f.pickup_date_key = w.date_key
GROUP BY w.is_rainy;

-- Q2. Which zones are the busiest for pickups?
SELECT z.zone_name, z.borough, COUNT(*) AS trips
FROM fact_trips f
JOIN dim_zone z ON f.pickup_zone_key = z.zone_key
GROUP BY z.zone_name, z.borough
ORDER BY trips DESC
LIMIT 10;

-- Q3. Which hours of the day are the busiest?
SELECT pickup_hour, COUNT(*) AS trips
FROM fact_trips
GROUP BY pickup_hour
ORDER BY pickup_hour;

-- Q4. How does temperature affect the daily number of trips?
SELECT CASE WHEN w.temp_mean < 0  THEN '1) below 0 C'
            WHEN w.temp_mean < 10 THEN '2) 0 - 10 C'
            WHEN w.temp_mean < 20 THEN '3) 10 - 20 C'
            ELSE '4) above 20 C' END                                    AS temperature_band,
       COUNT(DISTINCT f.pickup_date_key)                                AS days,
       ROUND(COUNT(*)::numeric / COUNT(DISTINCT f.pickup_date_key))     AS avg_trips_per_day
FROM fact_trips f
JOIN dim_weather w ON f.pickup_date_key = w.date_key
GROUP BY temperature_band
ORDER BY temperature_band;

-- Q5. Weekday vs weekend: trips per day, distance and fare
SELECT d.is_weekend,
       ROUND(COUNT(*)::numeric / COUNT(DISTINCT d.date_key)) AS avg_trips_per_day,
       ROUND(AVG(f.trip_distance), 2)                        AS avg_distance_miles,
       ROUND(AVG(f.fare_amount), 2)                          AS avg_fare
FROM fact_trips f
JOIN dim_date d ON f.pickup_date_key = d.date_key
GROUP BY d.is_weekend;

-- Q6. Quarantine report: how many rows each rule rejected
SELECT month, rule_name, bad_rows
FROM quarantine_summary
ORDER BY month, bad_rows DESC;
