import json
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from app.db.executor import execute_query

QUESTIONS_FILE = Path("evaluation/questions.json")


def main() -> None:
    """Validate that all reference SQL queries execute successfully."""

    with QUESTIONS_FILE.open(encoding="utf-8") as file:
        questions = json.load(file)

    passed = 0
    failed = 0

    for question in questions:
        try:
            execute_query(question["reference_sql"])
            passed += 1

        except (ValueError, SQLAlchemyError) as error:
            failed += 1
            print(
                f"FAIL | ID {question['id']} | "
                f"{question['question']}\n"
                f"Error: {error}"
            )

    print("\nREFERENCE SQL VALIDATION")
    print("=" * 40)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total: {len(questions)}")


if __name__ == "__main__":
    main()
