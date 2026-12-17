import time
from collections import Counter

from sqlalchemy.exc import SQLAlchemyError

from app.core.generator import generate_sql
from app.db.executor import execute_query
from app.db.schema import get_database_schema
from app.safety.validator import validate_sql


def evaluate_case(question: str, expected_sql: str) -> dict:
    """Evaluate generated SQL against an expected SQL query."""

    start_time = time.perf_counter()
    schema = get_database_schema()
    generated_sql = generate_sql(question, schema)

    is_valid, validation_message = validate_sql(generated_sql)

    if not is_valid:
        return {
            "question": question,
            "generated_sql": generated_sql,
            "valid_sql": False,
            "validation_message": validation_message,
            "execution_accuracy": False,
            "processing_time": round(time.perf_counter() - start_time, 3),
        }

    try:
        generated_results = execute_query(generated_sql)
    except (SQLAlchemyError, ValueError) as error:
        return {
            "question": question,
            "generated_sql": generated_sql,
            "valid_sql": True,
            "validation_message": f"SQL execution failed: {error}",
            "execution_accuracy": False,
            "processing_time": round(time.perf_counter() - start_time, 3),
        }

    expected_results = execute_query(expected_sql)

    if not expected_results and not generated_results:
        execution_accuracy = True
        validation_message = "Both queries returned no rows."

    elif not expected_results or not generated_results:
        execution_accuracy = False
        validation_message = "Only one query returned rows."

    else:
        expected_columns = list(expected_results[0].keys())
        generated_columns = set(generated_results[0].keys())
        missing_columns = set(expected_columns) - generated_columns

        if missing_columns:
            execution_accuracy = False
            validation_message = (
                f"Generated SQL is missing columns: "
                f"{', '.join(sorted(missing_columns))}"
            )
        else:
            generated_comparison = [
                tuple(row[column] for column in expected_columns)
                for row in generated_results
            ]

            expected_comparison = [
                tuple(row[column] for column in expected_columns)
                for row in expected_results
            ]

            execution_accuracy = Counter(generated_comparison) == Counter(
                expected_comparison
            )

    return {
        "question": question,
        "generated_sql": generated_sql,
        "valid_sql": True,
        "validation_message": validation_message,
        "execution_accuracy": execution_accuracy,
        "processing_time": round(time.perf_counter() - start_time, 3),
    }


def evaluate_dataset(test_cases: list[dict]) -> dict:
    """Evaluate multiple natural-language SQL test cases."""

    results = []

    for test_case in test_cases:
        result = evaluate_case(
            question=test_case["question"],
            expected_sql=test_case["expected_sql"],
        )

        results.append(result)

    total_cases = len(results)

    valid_sql_count = sum(result["valid_sql"] for result in results)

    accurate_count = sum(result["execution_accuracy"] for result in results)
    average_processing_time = (
        sum(result["processing_time"] for result in results) / total_cases
        if total_cases
        else 0
    )

    return {
        "total_cases": total_cases,
        "valid_sql_rate": (valid_sql_count / total_cases if total_cases else 0),
        "execution_accuracy": (accurate_count / total_cases if total_cases else 0),
        "results": results,
        "average_processing_time": round(average_processing_time, 3),
    }
