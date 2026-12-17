import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not configured.")

ADMIN_DATABASE_URL = DATABASE_URL.replace(
    "nl2sql_readonly:readonly_password",
    "nl2sql_user:nl2sql_password",
)

engine = create_engine(ADMIN_DATABASE_URL)

DATA_PATH = Path("data/processed")


def import_data() -> None:
    tables = [
        "accounts",
        "merchants",
        "categories",
        "transactions",
    ]

    with engine.begin() as connection:
        for table in tables:
            file_path = DATA_PATH / f"{table}.csv"
            df = pd.read_csv(file_path)
            if table == "transactions":
                df["transaction_date"] = pd.to_datetime(df["transaction_date"])

            df.to_sql(
                name=table,
                con=connection,
                if_exists="append",
                index=False,
                chunksize=10_000,
                method="multi",
            )

            print(f"Imported {len(df)} rows into {table}.")

    engine.dispose()
    print("Database import completed!")


if __name__ == "__main__":
    import_data()
