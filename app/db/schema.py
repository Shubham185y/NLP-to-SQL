from sqlalchemy import inspect

from app.db.session import engine


def get_database_schema() -> dict:
    inspector = inspect(engine)

    schema = {}

    for table_name in inspector.get_table_names():
        columns = inspector.get_columns(table_name)
        foreign_keys = inspector.get_foreign_keys(table_name)

        schema[table_name] = {
            "columns": [
                {
                    "name": column["name"],
                    "type": str(column["type"]),
                    "nullable": column["nullable"],
                }
                for column in columns
            ],
            "foreign_keys": [
                {
                    "column": foreign_key["constrained_columns"],
                    "references_table": foreign_key["referred_table"],
                    "references_column": foreign_key["referred_columns"],
                }
                for foreign_key in foreign_keys
            ],
        }

    return schema
