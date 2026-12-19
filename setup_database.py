"""Creates the PostgreSQL database if it does not exist yet. Run once:  python orchestration/setup_database.py"""
import os
import sys
import psycopg2

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

settings = dict(config.DB)
name = settings.pop("dbname")
conn = psycopg2.connect(dbname="postgres", **settings)
conn.autocommit = True
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
if cur.fetchone():
    print(f"Database '{name}' already exists.")
else:
    cur.execute(f'CREATE DATABASE "{name}"')
    print(f"Database '{name}' created.")
conn.close()
