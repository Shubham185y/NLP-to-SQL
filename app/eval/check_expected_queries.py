from app.db.executor import execute_query
from app.eval.test_cases import TEST_CASES

for index, case in enumerate(TEST_CASES, start=1):
    results = execute_query(case["expected_sql"])
    print(f"{index}. {len(results)} rows returned")
