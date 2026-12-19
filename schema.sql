-- Star schema for NYC taxi trips + weather
-- GRAIN of fact_trips: one row = one taxi trip

CREATE TABLE IF NOT EXISTS dim_date (
    date_key    INT PRIMARY KEY,          -- 20240115
    full_date   DATE NOT NULL,
    year        INT,
    month       INT,
    day         INT,
    day_name    VARCHAR(10),
    is_weekend  BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_zone (
    zone_key      INT PRIMARY KEY,        -- TLC LocationID
    borough       VARCHAR(50),
    zone_name     VARCHAR(100),
    service_zone  VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_payment (
    payment_key   INT PRIMARY KEY,
    payment_type  VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS dim_weather (
    date_key          INT PRIMARY KEY REFERENCES dim_date(date_key),
    temp_mean         NUMERIC(5,1),
    precipitation_mm  NUMERIC(6,1),
    is_rainy          BOOLEAN
);

CREATE TABLE IF NOT EXISTS fact_trips (
    trip_id          BIGSERIAL PRIMARY KEY,
    pickup_date_key  INT REFERENCES dim_date(date_key),
    pickup_hour      SMALLINT,
    pickup_zone_key  INT REFERENCES dim_zone(zone_key),
    dropoff_zone_key INT REFERENCES dim_zone(zone_key),
    payment_key      INT REFERENCES dim_payment(payment_key),
    passenger_count  SMALLINT,
    trip_distance    NUMERIC(8,2),
    trip_minutes     NUMERIC(8,2),
    fare_amount      NUMERIC(8,2),
    tip_amount       NUMERIC(8,2),
    total_amount     NUMERIC(8,2)
);

CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_trips(pickup_date_key);

-- how many rows each quality rule sent to quarantine
CREATE TABLE IF NOT EXISTS quarantine_summary (
    month      VARCHAR(7),
    rule_name  VARCHAR(50),
    bad_rows   INT,
    loaded_at  TIMESTAMP DEFAULT NOW()
);
