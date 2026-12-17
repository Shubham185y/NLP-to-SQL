from app.eval.evaluator import evaluate_dataset
from app.eval.test_cases import TEST_CASES


def main() -> None:
    print("Starting NL-to-SQL evaluation...")
    print(f"Total test cases: {len(TEST_CASES)}")
    print("This may take a few minutes.\n")

    report = evaluate_dataset(TEST_CASES)

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total cases: {report['total_cases']}")
    print(f"Valid SQL rate: {report['valid_sql_rate']:.1%}")
    print(f"Execution accuracy: {report['execution_accuracy']:.1%}")
    print(
        "Average processing time: " f"{report['average_processing_time']:.2f} seconds"
    )

    print("\n========== INDIVIDUAL RESULTS ==========")

    for index, result in enumerate(report["results"], start=1):
        print(f"\nCase {index}: {result['question']}")
        print(f"Valid SQL: {result['valid_sql']}")
        print(f"Execution accuracy: {result['execution_accuracy']}")
        print(f"Processing time: {result['processing_time']:.2f}s")

        if not result["execution_accuracy"]:
            print(f"Details: {result.get('validation_message', 'No details')}")
            print("Generated SQL:")
            print(result.get("generated_sql", "Not available"))


if __name__ == "__main__":
    main()
