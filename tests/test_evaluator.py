from app.eval.evaluator import evaluate_case, evaluate_dataset


def test_evaluate_category_totals(monkeypatch):
    expected_sql = """
        SELECT
            c.name AS name,
            SUM(t.amount) AS total_amount
        FROM transactions t
        JOIN categories c
            ON t.category_id = c.id
        GROUP BY c.name
        ORDER BY total_amount DESC
        LIMIT 100
    """

    monkeypatch.setattr(
        "app.eval.evaluator.generate_sql",
        lambda question, schema: expected_sql,
    )

    result = evaluate_case(
        question="Show total transaction amount by category",
        expected_sql=expected_sql,
    )

    assert result["valid_sql"] is True
    assert result["execution_accuracy"] is True


def test_evaluate_dataset(monkeypatch):
    fake_results = [
        {
            "question": "Question 1",
            "valid_sql": True,
            "execution_accuracy": True,
            "processing_time": 1.2,
        },
        {
            "question": "Question 2",
            "valid_sql": False,
            "execution_accuracy": False,
            "processing_time": 0.8,
        },
    ]

    def fake_evaluate_case(question, expected_sql):
        return fake_results[0] if question == "Question 1" else fake_results[1]

    monkeypatch.setattr(
        "app.eval.evaluator.evaluate_case",
        fake_evaluate_case,
    )

    test_cases = [
        {"question": "Question 1", "expected_sql": "SELECT 1 LIMIT 1"},
        {"question": "Question 2", "expected_sql": "SELECT 2 LIMIT 1"},
    ]

    report = evaluate_dataset(test_cases)

    assert report["total_cases"] == 2
    assert report["valid_sql_rate"] == 0.5
    assert report["execution_accuracy"] == 0.5
    assert report["average_processing_time"] == 1.0
    assert len(report["results"]) == 2


def test_evaluate_case_when_both_queries_return_empty(monkeypatch):
    monkeypatch.setattr(
        "app.eval.evaluator.get_database_schema",
        dict,
    )
    monkeypatch.setattr(
        "app.eval.evaluator.generate_sql",
        lambda question, schema: "SELECT 1 LIMIT 10",
    )
    monkeypatch.setattr(
        "app.eval.evaluator.validate_sql",
        lambda sql: (True, "SQL query is valid."),
    )
    monkeypatch.setattr(
        "app.eval.evaluator.execute_query",
        lambda sql: [],
    )

    result = evaluate_case(
        question="Find transactions that do not exist",
        expected_sql="SELECT 1 LIMIT 10",
    )

    assert result["valid_sql"] is True
    assert result["execution_accuracy"] is True
    assert result["validation_message"] == "Both queries returned no rows."


def test_evaluate_case_detects_duplicate_row_difference(monkeypatch):
    monkeypatch.setattr(
        "app.eval.evaluator.get_database_schema",
        dict,
    )
    monkeypatch.setattr(
        "app.eval.evaluator.generate_sql",
        lambda question, schema: "SELECT name FROM categories LIMIT 10",
    )
    monkeypatch.setattr(
        "app.eval.evaluator.validate_sql",
        lambda sql: (True, "SQL query is valid."),
    )

    def fake_execute_query(sql):
        if "categories" in sql:
            return [
                {"name": "Food"},
                {"name": "Travel"},
            ]

        return [
            {"name": "Food"},
            {"name": "Food"},
            {"name": "Travel"},
        ]

    monkeypatch.setattr(
        "app.eval.evaluator.execute_query",
        fake_execute_query,
    )

    result = evaluate_case(
        question="Show category names",
        expected_sql="SELECT name FROM expected LIMIT 10",
    )

    assert result["valid_sql"] is True
    assert result["execution_accuracy"] is False
