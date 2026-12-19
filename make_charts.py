"""Run the analytics queries and save simple charts to analytics/charts/."""
import os
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sqlalchemy import create_engine

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

CHART_DIR = os.path.join(config.BASE_DIR, "analytics", "charts")
db = config.DB
engine = create_engine(
    f"postgresql+psycopg2://{db['user']}:{db['password']}@{db['host']}:{db['port']}/{db['dbname']}"
)


def save(name):
    plt.tight_layout()
    plt.savefig(os.path.join(CHART_DIR, name), dpi=120)
    plt.close()
    print("saved", name)


# Chart 1: trips per hour
df = pd.read_sql("SELECT pickup_hour, COUNT(*) AS trips FROM fact_trips GROUP BY pickup_hour ORDER BY 1", engine)
plt.bar(df["pickup_hour"], df["trips"])
plt.title("Taxi trips by hour of the day")
plt.xlabel("Hour")
plt.ylabel("Trips")
save("trips_by_hour.png")

# Chart 2: rainy vs dry days
df = pd.read_sql("""
    SELECT CASE WHEN w.is_rainy THEN 'Rainy' ELSE 'Dry' END AS weather,
           ROUND(COUNT(*)::numeric / COUNT(DISTINCT f.pickup_date_key)) AS avg_trips_per_day
    FROM fact_trips f JOIN dim_weather w ON f.pickup_date_key = w.date_key
    GROUP BY w.is_rainy""", engine)
plt.bar(df["weather"], df["avg_trips_per_day"].astype(float), color=["orange", "steelblue"])
plt.title("Average trips per day: rainy vs dry")
plt.ylabel("Trips per day")
save("rain_vs_dry.png")

# Chart 3: top 10 pickup zones
df = pd.read_sql("""
    SELECT z.zone_name, COUNT(*) AS trips FROM fact_trips f
    JOIN dim_zone z ON f.pickup_zone_key = z.zone_key
    GROUP BY z.zone_name ORDER BY trips DESC LIMIT 10""", engine)
plt.barh(df["zone_name"][::-1], df["trips"][::-1])
plt.title("Top 10 pickup zones")
plt.xlabel("Trips")
save("top_zones.png")

# Chart 4: temperature vs daily trips
df = pd.read_sql("""
    SELECT w.temp_mean, COUNT(*) AS trips FROM fact_trips f
    JOIN dim_weather w ON f.pickup_date_key = w.date_key
    GROUP BY w.date_key, w.temp_mean""", engine)
plt.scatter(df["temp_mean"].astype(float), df["trips"])
plt.title("Daily temperature vs number of trips")
plt.xlabel("Mean temperature (C)")
plt.ylabel("Trips per day")
save("temperature_vs_trips.png")
