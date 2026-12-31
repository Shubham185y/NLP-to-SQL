import csv
import json
import statistics
import time
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from openai import OpenAIError
from sqlalchemy.exc import SQLAlchemyError

from app.core.generator import generate_sql
from app.db.executor import execute_query
from app.db.schema import get_database_schema
from app.safety.validator import validate_sql

BASE_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = BASE_DIR / "questions.json"
REPORT_DIR = BASE_DIR / "reports"

RUNS_PER_QUESTION = 1


def normalize_value(value):
    """Convert database values into comparable representations."""
    if isinstance(value, Decimal):
        return ("decimal", str(value.normalize()))

    if isinstance(value, (datetime, date)):
        return ("datetime", value.isoformat())

    if isinstance(value, float):
        return ("float", round(value, 8))

    if value is None:
        return ("none", None)

    return (type(value).__name__, value)


def normalize_results(results, ordered=False):
    """Normalize result rows while preserving duplicate records."""
    normalized_rows = []

    for row in results:
        normalized_row = tuple(
            sorted(
                (
                    str(column).lower(),
                    normalize_value(value),
                )
                for column, value in row.items()
            )
        )

        normalized_rows.append(normalized_row)

    if not ordered:
        normalized_rows.sort(key=repr)

    return normalized_rows


def compare_results(reference, generated, ordered=False):
    """Compare result sets independently of column selection order."""
    return normalize_results(reference, ordered) == normalize_results(
        generated, ordered
    )


def percentile_95(values):
    """Calculate p95 using the nearest-rank method."""
    if not values:
        return 0.0

    sorted_values = sorted(values)
    index = max(0, int(0.95 * len(sorted_values) + 0.999999) - 1)

    return sorted_values[index]


def save_reports(records, summary):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = REPORT_DIR / "evaluation_results.csv"
    json_path = REPORT_DIR / "evaluation_summary.json"

    if records:
        with csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(records[0].keys()),
            )
            writer.writeheader()
            writer.writerows(records)

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4, default=str)

    print(f"\nCSV report: {csv_path}")
    print(f"JSON report: {json_path}")


def main():
    with QUESTIONS_FILE.open(encoding="utf-8") as file:
        questions = json.load(file)

    print(f"Loaded {len(questions)} benchmark questions.")
    print(f"Runs per question: {RUNS_PER_QUESTION}")

    print("\nExecuting reference SQL queries...")

    reference_results = {}

    for question in questions:
        reference_results[question["id"]] = execute_query(question["reference_sql"])

    print("All reference queries executed successfully.")

    records = []
    latencies = []

    for question in questions:
        question_id = question["id"]

        print(f"\nQuestion {question_id}/{len(questions)}: " f"{question['question']}")

        for run_number in range(1, RUNS_PER_QUESTION + 1):
            total_start = time.perf_counter()

            generation_latency = 0.0
            execution_latency = 0.0

            generation_success = False
            validation_passed = False
            execution_success = False
            accuracy = False

            generated_sql = ""
            error_stage = ""
            error_message = ""

            try:
                schema = get_database_schema()

                generation_start = time.perf_counter()

                generated_sql = generate_sql(question["question"], schema)

                generation_latency = time.perf_counter() - generation_start

                if not generated_sql.strip():
                    raise ValueError("LLM returned an empty SQL response.")

                generation_success = True

                is_valid, validation_message = validate_sql(generated_sql)

                validation_passed = is_valid

                if not is_valid:
                    raise ValueError(f"SQL validation failed: {validation_message}")

                execution_start = time.perf_counter()

                generated_results = execute_query(generated_sql)

                execution_latency = time.perf_counter() - execution_start

                execution_success = True

                ordered = "ORDER BY" in (question["reference_sql"].upper())

                accuracy = compare_results(
                    reference_results[question_id],
                    generated_results,
                    ordered=ordered,
                )

            except (OpenAIError, SQLAlchemyError, ValueError) as error:
                error_message = str(error)

                if not generation_success:
                    error_stage = "generation"
                elif not validation_passed:
                    error_stage = "validation"
                elif not execution_success:
                    error_stage = "execution"
                else:
                    error_stage = "comparison"

            total_latency = time.perf_counter() - total_start
            latencies.append(total_latency)

            record = {
                "question_id": question_id,
                "run": run_number,
                "category": question["category"],
                "difficulty": question["difficulty"],
                "question": question["question"],
                "reference_sql": question["reference_sql"],
                "generated_sql": generated_sql,
                "generation_success": generation_success,
                "error_stage": error_stage,
                "validation_passed": validation_passed,
                "execution_success": execution_success,
                "accuracy": accuracy,
                "generation_latency_seconds": round(generation_latency, 4),
                "execution_latency_seconds": round(execution_latency, 4),
                "total_latency_seconds": round(total_latency, 4),
                "error": error_message,
            }

            records.append(record)

            print(
                f"Run {run_number}: "
                f"Generated={generation_success}, "
                f"Valid={validation_passed}, "
                f"Executed={execution_success}, "
                f"Correct={accuracy}, "
                f"Latency={total_latency:.3f}s"
            )

    total_runs = len(records)

    generation_count = sum(record["generation_success"] for record in records)

    valid_count = sum(record["validation_passed"] for record in records)

    execution_count = sum(record["execution_success"] for record in records)

    correct_count = sum(record["accuracy"] for record in records)

    error_breakdown = Counter(
        record["error_stage"] for record in records if record["error_stage"]
    )

    question_passes = sum(
        all(
            record["accuracy"]
            for record in records
            if record["question_id"] == question["id"]
        )
        for question in questions
    )

    generation_latencies = [
        record["generation_latency_seconds"]
        for record in records
        if record["generation_success"]
    ]

    execution_latencies = [
        record["execution_latency_seconds"]
        for record in records
        if record["execution_success"]
    ]

    category_results = {}

    for category in sorted({question["category"] for question in questions}):
        category_records = [
            record for record in records if record["category"] == category
        ]

        category_correct = sum(record["accuracy"] for record in category_records)

        category_results[category] = {
            "total": len(category_records),
            "correct": category_correct,
            "accuracy_percent": round(
                category_correct / len(category_records) * 100,
                2,
            ),
        }

    summary = {
        "total_questions": len(questions),
        "runs_per_question": RUNS_PER_QUESTION,
        "total_runs": total_runs,
        "generation_success_count": generation_count,
        "generation_success_rate_percent": round(
            generation_count / total_runs * 100, 2
        ),
        "valid_sql_count": valid_count,
        "valid_sql_rate_percent": round(valid_count / total_runs * 100, 2),
        "execution_success_count": execution_count,
        "execution_success_rate_percent": round(execution_count / total_runs * 100, 2),
        "correct_result_count": correct_count,
        "run_accuracy_percent": round(correct_count / total_runs * 100, 2),
        "question_accuracy_percent": round(question_passes / len(questions) * 100, 2),
        "error_rate_percent": round(
            (total_runs - execution_count) / total_runs * 100, 2
        ),
        "validation_success_given_generation_percent": (
            round(valid_count / generation_count * 100, 2) if generation_count else 0
        ),
        "execution_success_given_valid_sql_percent": (
            round(execution_count / valid_count * 100, 2) if valid_count else 0
        ),
        "generation_latency_p50_seconds": (
            round(statistics.median(generation_latencies), 4)
            if generation_latencies
            else None
        ),
        "generation_latency_p95_seconds": (
            round(percentile_95(generation_latencies), 4)
            if generation_latencies
            else None
        ),
        "execution_latency_p50_seconds": (
            round(statistics.median(execution_latencies), 4)
            if execution_latencies
            else None
        ),
        "execution_latency_p95_seconds": (
            round(percentile_95(execution_latencies), 4)
            if execution_latencies
            else None
        ),
        "end_to_end_latency_p50_seconds": (
            round(statistics.median(latencies), 4) if latencies else None
        ),
        "end_to_end_latency_p95_seconds": (
            round(percentile_95(latencies), 4) if latencies else None
        ),
        "category_results": category_results,
        "error_breakdown": dict(error_breakdown),
    }

    print("\n" + "=" * 50)
    print("NL-TO-SQL EVALUATION SUMMARY")
    print("=" * 50)

    for metric, value in summary.items():
        print(f"{metric}: {value}")

    save_reports(records, summary)


if __name__ == "__main__":
    main()
