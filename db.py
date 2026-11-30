# Single point of contact with SQL Server for the notebooks. The notebooks in
# this project only read views (created by sql/01_views.sql in SSMS); the
# Streamlit dashboard never touches the database - it reads static CSV files
# exported by the notebooks into data/app/.
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from sqlalchemy import create_engine, text

import config


def get_engine():
    return create_engine(config.sqlalchemy_url(), fast_executemany=True, echo=False)


def query_df(sql):
    """Run a read-only SELECT and return a DataFrame."""
    engine = get_engine()
    try:
        return pd.read_sql_query(text(sql), engine)
    finally:
        engine.dispose()


if __name__ == '__main__':
    print(f'Server:   {config.DB_SERVER}')
    print(f'Database: {config.DB_NAME}')
    print(f'Driver:   {config.DB_DRIVER}')
    engine = get_engine()
    with engine.connect() as conn:
        views = [r[0] for r in conn.execute(text(
            "SELECT name FROM sys.views ORDER BY name"))]
    engine.dispose()
    print(f'Connection OK. Views in "{config.DB_NAME}":')
    for v in views:
        print(f'  - {v}')
