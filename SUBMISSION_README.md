# Submission package — NYC Taxi + Weather Data Engineering Pipeline

## Contents
- `ingestion/`: source ingestion for NYC Yellow Taxi, taxi zones, and weather.
- `transformations/`: cleaning, quality checks, and Gold aggregation.
- `orchestration/`: pipeline runner, database setup, proof tests, row counts, and run log.
- `warehouse/`: PostgreSQL star-schema and warehouse loader.
- `analytics/`: SQL business questions and chart generation.
- `data/`: included reference, weather, Gold outputs, quality reports, and small sample CSVs.
- `report/`: report draft and architecture/star-schema diagrams.
- `notebooks/NYC_Taxi_Pipeline_Colab.ipynb`: the Colab notebook uploaded by the project owner, including execution outputs.

## Important data note
The full monthly Yellow Taxi Parquet files and full Silver trip-level Parquet outputs are not included in this ZIP because they are large runtime-generated datasets. The notebook's recorded verification output shows these files were present and readable in the Colab runtime:
- Bronze: Jan 2,964,624; Feb 3,007,526; Mar 3,582,628 rows.
- Silver clean: Jan 2,964,624; Feb 3,007,525; Mar 3,582,628 rows.
- Silver valid: Jan 2,838,810; Feb 2,868,399; Mar 3,400,994 rows.
- Gold daily summaries: 31, 29, and 31 rows respectively.
These figures are transcribed from the notebook's saved cell outputs; they are not a fresh rerun performed while building this package.

## Re-run
Open the notebook in Google Colab and run its cells in order. The pipeline requires internet access to download the public taxi data and weather data, and a PostgreSQL service for warehouse loading and proof tests.

## Before final submission
Review `report/report.docx` and replace any remaining placeholders or draft statements with verified project details. Keep screenshots of successful pipeline, incremental-load, idempotency, SQL, and chart outputs as evidence if your instructor requires them.
