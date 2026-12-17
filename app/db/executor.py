from sqlalchemy import text

from app.db.session import engine
from app.safety.validator import validate_sql

MAX_QUERY_COST = 100000


def execute_query(sql: str) -> list[dict]:
    is_valid, message = validate_sql(sql)

    if not is_valid:
        raise ValueError(f"SQL validation failed: {message}")

    with engine.connect() as connection:
        with connection.begin():
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            connection.execute(text("SET LOCAL statement_timeout = '5s'"))
        explain_result = connection.execute(text(f"EXPLAIN (FORMAT JSON) {sql}"))

        query_plan = explain_result.scalar_one()
        total_cost = query_plan[0]["Plan"]["Total Cost"]

        if total_cost > MAX_QUERY_COST:
            raise ValueError(f"Query is too expensive. Estimated cost: {total_cost}")

        result = connection.execute(text(sql))

        rows = [dict(row) for row in result.mappings().all()]

    return rows
