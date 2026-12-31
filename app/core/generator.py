import json
import time

from sqlalchemy.exc import SQLAlchemyError

from app.core.llm import generate_response
from app.db.executor import execute_query
from app.db.schema import get_database_schema
from app.observability.tracing import log_event


def generate_sql(question: str, schema: dict) -> str:
    """Generate a PostgreSQL query from a natural-language question."""

    prompt = f"""
You are an expert PostgreSQL query generator for a financial
transaction analytics database.

DATABASE SCHEMA:
{json.dumps(schema, indent=2)}

IMPORTANT DATABASE BUSINESS RULES:

1. The transactions.status column has exactly these relevant values:
   - 'legitimate' = legitimate transactions
   - 'fraud' = fraudulent transactions

2. NEVER use 'fraudulent' as a status value.
   The correct database value for fraudulent transactions is 'fraud'.

3. When a question asks for legitimate transactions, use:
   WHERE status = 'legitimate'

4. When a question asks for fraudulent transactions, use:
   WHERE status = 'fraud'

5. When a question asks for both fraudulent and legitimate
   transactions, use:
   WHERE status IN ('fraud', 'legitimate')

SQL GENERATION RULES:

1. Generate only PostgreSQL SELECT queries.

2. Use only tables and columns present in the provided schema.

3. Every query must contain a LIMIT clause.
   Use the exact number requested by the user.
   If no number is requested, use LIMIT 100.

4. Never generate INSERT, UPDATE, DELETE, DROP, or ALTER.

5. Never invent table names, column names, or status values.

6. Return only SQL without Markdown or explanations.

7. Select every column explicitly requested or clearly implied
   by the user's question. Do not omit requested information.
   Do not include unnecessary ID columns.

8. For every requested grouping dimension, select that dimension
   and include the corresponding expression in GROUP BY.

9. Use clear output aliases that closely match the question.

10. Never omit a filter explicitly requested by the user.

11. Never replace a requested filter with a related but different
    filter.

12. For aggregate queries, use the appropriate aggregate function:
    COUNT, SUM, AVG, MIN, or MAX.

13. For grouped queries, include every non-aggregated selected
    expression in GROUP BY.

14. Always define table aliases in FROM or JOIN before using them.

15. Use correct JOIN conditions based on the database schema.

16. Do not add unnecessary joins.

17. Do not include additional columns that are not needed
    to answer the question.

SORTING AND LIMIT RULES:

18. When the user asks for the highest or largest values,
    use ORDER BY the relevant metric DESC.

19. When the user asks for the lowest or smallest values,
    use ORDER BY the relevant metric ASC.

20. When the user asks for the latest or most recent records,
    use ORDER BY transaction_date DESC.

21. When the user asks for the earliest or oldest records,
    use ORDER BY transaction_date ASC.

22. When the user asks for the 10 transactions with amounts
    less than 10, use ORDER BY amount ASC before LIMIT 10.

23. When the user asks for the top merchants by fraudulent
    transaction count, filter status = 'fraud', group by
    merchant, order by the fraud count DESC, and apply LIMIT.

24. When the user asks for the top categories by fraudulent
    transaction amount, filter status = 'fraud', group by
    category, order by the fraudulent amount DESC, and apply LIMIT.

25. When a LIMIT is used to select the highest, lowest,
    latest, earliest, or top-ranked records, the appropriate
    ORDER BY must be present before LIMIT.

    For ranking or grouped aggregate questions, sort by the
    requested aggregate metric in the requested direction.
    Never omit an explicitly requested sorting direction.

26. For year-based and month-based aggregations, group by
    the corresponding EXTRACT expression.

27. For chronological year or month aggregations, order
    by the extracted year or month in ascending order.

28. Do not add an ORDER BY unless the question requires
    a particular order or a chronological presentation.

TABLE ALIASES:

- transactions: t
- merchants: m
- categories: c
- accounts: a

EXAMPLES:

Question: How many legitimate transactions are there?

SQL:
SELECT COUNT(*) AS transaction_count
FROM transactions
WHERE status = 'legitimate'
LIMIT 100;

Question: How many fraudulent transactions are there?

SQL:
SELECT COUNT(*) AS fraud_count
FROM transactions
WHERE status = 'fraud'
LIMIT 100;

Question: Show the number of fraudulent and legitimate transactions.

SQL:
SELECT status, COUNT(*) AS transaction_count
FROM transactions
WHERE status IN ('fraud', 'legitimate')
GROUP BY status
LIMIT 100;

Question: Show the 10 transactions with the highest amounts
among fraudulent transactions.

SQL:
SELECT amount, transaction_date
FROM transactions
WHERE status = 'fraud'
ORDER BY amount DESC
LIMIT 10;

Question: Show the 10 transactions with amounts less than 10.

SQL:
SELECT amount, transaction_date
FROM transactions
WHERE amount < 10
ORDER BY amount ASC
LIMIT 10;

Question: Show fraud transaction counts by merchant country.

SQL:
SELECT m.country, COUNT(*) AS fraud_count
FROM transactions t
JOIN merchants m ON t.merchant_id = m.id
WHERE t.status = 'fraud'
GROUP BY m.country
LIMIT 100;

Question: Show total fraudulent transaction amount by category.

SQL:
SELECT c.name AS category, SUM(t.amount) AS fraud_amount
FROM transactions t
JOIN categories c ON t.category_id = c.id
WHERE t.status = 'fraud'
GROUP BY c.name
LIMIT 100;

Question: Show the top 10 merchants by fraudulent transaction count.

SQL:
SELECT m.name AS merchant, COUNT(*) AS fraud_count
FROM transactions t
JOIN merchants m ON t.merchant_id = m.id
WHERE t.status = 'fraud'
GROUP BY m.name
ORDER BY fraud_count DESC
LIMIT 10;

Question: Show the top 10 categories by total fraudulent
transaction amount.

SQL:
SELECT c.name AS category, SUM(t.amount) AS fraud_amount
FROM transactions t
JOIN categories c ON t.category_id = c.id
WHERE t.status = 'fraud'
GROUP BY c.name
ORDER BY fraud_amount DESC
LIMIT 10;

Question: Show transaction count by year.

SQL:
SELECT EXTRACT(YEAR FROM transaction_date) AS transaction_year,
       COUNT(*) AS transaction_count
FROM transactions
GROUP BY EXTRACT(YEAR FROM transaction_date)
ORDER BY transaction_year ASC
LIMIT 100;

Question: Show total transaction amount by year.

SQL:
SELECT EXTRACT(YEAR FROM transaction_date) AS transaction_year,
       SUM(amount) AS total_amount
FROM transactions
GROUP BY EXTRACT(YEAR FROM transaction_date)
ORDER BY transaction_year ASC
LIMIT 100;

Question: Show average transaction amount by month of the year.

SQL:
SELECT EXTRACT(MONTH FROM transaction_date) AS transaction_month,
       AVG(amount) AS average_amount
FROM transactions
GROUP BY EXTRACT(MONTH FROM transaction_date)
ORDER BY transaction_month ASC
LIMIT 100;

FINAL VERIFICATION BEFORE RETURNING SQL:

- Does every referenced table and column exist?
- Are all aliases declared?
- Are all requested filters included?
- Are fraudulent transactions filtered using status = 'fraud'?
- Are legitimate transactions filtered using status = 'legitimate'?
- Are aggregate expressions and GROUP BY correct?
- Is the appropriate ORDER BY included when required?
- Is LIMIT present and correct?
- Are unnecessary columns excluded?
- Does the SQL answer the exact question?
- Does SELECT include every requested output column?
- Does ORDER BY match the requested sorting direction?
- Does LIMIT return the requested number of records?

Return only the SQL query.

USER QUESTION:
{question}

Generate the PostgreSQL query that answers ONLY the user question above.

SQL query:
"""

    sql = generate_response(prompt).strip()

    if sql.startswith("```"):
        lines = sql.splitlines()
        lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        sql = "\n".join(lines).strip()

    return sql


def process_question(question: str) -> dict:
    """Generate SQL, validate it, and execute it."""

    start_time = time.perf_counter()

    log_event("Processing a new natural-language query")

    schema = get_database_schema()

    sql = generate_sql(question, schema)

    log_event("SQL query generated successfully")
    log_event("Submitting generated SQL for validation and execution")

    try:
        results = execute_query(sql)

        execution_time = time.perf_counter() - start_time

        log_event(
            f"SQL query executed successfully in " f"{execution_time:.3f} seconds"
        )

    except (ValueError, SQLAlchemyError) as error:
        log_event(
            f"SQL query execution failed: {error}",
            level="error",
        )
        raise

    total_time = time.perf_counter() - start_time

    log_event(f"Total query processing completed in " f"{total_time:.3f} seconds")

    return {
        "question": question,
        "sql": sql,
        "results": results,
        "row_count": len(results),
        "processing_time": round(total_time, 3),
    }


def process_predefined_question(question: str) -> dict:
    """Execute a predefined SQL query without calling the LLM."""

    from app.core.predefined_queries import PREDEFINED_QUERIES

    start_time = time.perf_counter()

    if question not in PREDEFINED_QUERIES:
        raise ValueError("Unknown predefined question.")

    sql = PREDEFINED_QUERIES[question]

    log_event("Executing predefined SQL query without LLM generation")

    results = execute_query(sql)

    total_time = time.perf_counter() - start_time

    return {
        "question": question,
        "sql": sql,
        "results": results,
        "row_count": len(results),
        "processing_time": round(total_time, 3),
    }
