"""Draws the architecture diagram and the star schema diagram (PNG) for the report."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, text, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=color, ec="black"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.5))


# ---- architecture: Warehouse and Gold are separate downstream branches ----
fig, ax = plt.subplots(figsize=(14, 6))
ax.set_xlim(0, 14); ax.set_ylim(0, 6); ax.axis("off")
ax.text(7, 5.65, "Automated NYC Taxi + Weather Data Engineering Pipeline",
        ha="center", fontsize=13, weight="bold")
box(ax, 0.2, 3.9, 1.8, 0.75, "NYC taxi trips\\nParquet", "#dbeafe")
box(ax, 0.2, 2.75, 1.8, 0.75, "Taxi zones\\nCSV", "#dbeafe")
box(ax, 0.2, 1.6, 1.8, 0.75, "Open-Meteo\\nJSON API", "#dbeafe")
box(ax, 2.45, 2.75, 1.45, 0.75, "Ingestion\\nTask 1", "#fef3c7")
box(ax, 4.25, 2.75, 1.45, 0.75, "BRONZE\\nRaw files", "#fde68a")
box(ax, 6.05, 2.75, 1.45, 0.75, "Cleaning\\nTask 2", "#fef3c7")
box(ax, 7.85, 2.75, 1.55, 0.75, "SILVER\\nParquet", "#e5e7eb")
box(ax, 9.75, 2.75, 1.55, 0.75, "Quality checks\\nTask 3", "#fef3c7")
box(ax, 11.65, 4.15, 2.0, 0.85, "PostgreSQL\\nSTAR SCHEMA", "#bbf7d0")
box(ax, 11.65, 1.55, 2.0, 0.85, "GOLD\\nDaily summary", "#fcd34d")
box(ax, 7.85, 0.55, 1.55, 0.75, "QUARANTINE\\nRejected rows", "#fecaca")
box(ax, 11.65, 0.25, 2.0, 0.75, "SQL + charts\\nAnalytics", "#e9d5ff")
# Main ingestion / cleaning / quality path
for a,b,c,d in [(2.0,4.25,2.45,3.15),(2.0,3.1,2.45,3.1),(2.0,1.98,2.45,3.0),
                (3.9,3.12,4.25,3.12),(5.7,3.12,6.05,3.12),
                (7.5,3.12,7.85,3.12),(9.4,3.12,9.75,3.12),
                (11.3,3.25,11.65,4.55),(10.5,2.75,8.65,1.3),
                (11.3,2.9,12.1,2.4),(12.65,4.15,12.65,1.0)]:
    arrow(ax,a,b,c,d)
ax.text(10.65, 4.95, "Fact table is loaded from SILVER valid trips", ha="center", fontsize=8)
ax.text(10.65, 1.1, "Separate branch: SILVER valid trips + SILVER weather → GOLD", ha="center", fontsize=8)
ax.text(7, 0.05, "Gold is not the source for fact_trips. The warehouse depends on SILVER/trips_valid.",
        ha="center", fontsize=9, weight="bold")
plt.savefig(os.path.join(OUT, "architecture.png"), dpi=170, bbox_inches="tight")
plt.close()

# ---- star schema ----
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.set_xlim(0, 10); ax.set_ylim(0, 5.5); ax.axis("off")
box(ax, 3.6, 1.7, 2.8, 2.3,
    "fact_trips\n(grain: 1 row = 1 trip)\n\npickup_date_key (FK)\npickup_hour\npickup_zone_key (FK)\ndropoff_zone_key (FK)\npayment_key (FK)\npassenger_count, trip_distance\ntrip_minutes, fare_amount\ntip_amount, total_amount", "#bbf7d0")
box(ax, 0.2, 3.9, 2.6, 1.3, "dim_date\ndate_key, full_date, year,\nmonth, day, day_name, is_weekend", "#dbeafe")
box(ax, 7.2, 3.9, 2.6, 1.3, "dim_weather\ndate_key (FK), temp_mean,\nprecipitation_mm, is_rainy", "#dbeafe")
box(ax, 0.2, 0.2, 2.6, 1.3, "dim_zone\nzone_key, borough,\nzone_name, service_zone", "#dbeafe")
box(ax, 7.2, 0.2, 2.6, 1.3, "dim_payment\npayment_key, payment_type", "#dbeafe")
arrow(ax, 2.8, 4.3, 4.2, 4.0)
arrow(ax, 2.8, 1.0, 3.6, 2.2)
arrow(ax, 7.2, 1.0, 6.4, 2.2)
arrow(ax, 7.2, 4.5, 2.8, 4.7)
ax.text(5, 5.3, "Star schema (zone dimension is used for both pickup and dropoff)", ha="center", weight="bold")
plt.savefig(os.path.join(OUT, "star_schema.png"), dpi=150, bbox_inches="tight")
plt.close()
print("diagrams saved")
