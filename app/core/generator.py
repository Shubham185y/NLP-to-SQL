import json
import time

from app.core.llm import generate_response
from app.db.executor import execute_query
from app.db.schema import get_database_schema
from app.observability.tracing import log_event


def generate_sql(question: str, schema: dict) -> str:
    """Generate a PostgreSQL query from a natural-language question."""

    prompt = f"""
You are an expert PostgreSQL query generator.

Database schema:
{json.dumps(schema, indent=2)}

User question:
{question}

Rules:
1. Generate only PostgreSQL SELECT queries.
2. Use only tables and columns present in the schema.
3. If the user asks for a specific number of rows, use exactly that
   number in the LIMIT clause.
   For example, "show me the 10 most recent transactions" means LIMIT 10.
   If no number is specified, use LIMIT 100.
   Never default to LIMIT 1000.
4. Never generate INSERT, UPDATE, DELETE, DROP, or ALTER.
5. Do not invent table or column names.
6. Return only the SQL query, without markdown or explanations.
7. Select only the columns explicitly requested or necessary
   to answer the user's question. Do not include unnecessary
   ID columns in the SELECT clause.

8. For every requested grouping dimension, select that exact
   dimension and include it in GROUP BY. For example, if the
   question asks for totals by category, group by category;
   if it asks for counts by country, group by country.
   Never substitute a related column.

9. Use clear output aliases that closely match the terminology
   in the user's question. Examples:
   - Category name: AS category
   - Merchant name: AS merchant
   - Average amount: AS average_amount
   - Distinct account count: AS account_count

10. Do not select IDs unless the user explicitly asks for them
    or they are necessary to answer the question.

11. Before returning SQL, verify that every requested metric
    and grouping dimension is present in the SELECT clause
    and that all required grouping dimensions appear in GROUP BY.

12. Always use the exact table names from the provided schema.
    When using aliases, define each alias in the FROM or JOIN
    clause before referencing it. Never invent table aliases.

13. For categories, use the table name categories or a
    consistently defined alias such as c.
    For merchants, use merchants or a consistently defined
    alias such as m.
    For accounts, use accounts or a consistently defined
    alias such as a.
    For transactions, use transactions or a consistently
    defined alias such as t.

14. Verify that every table reference in SELECT, JOIN,
    WHERE, and GROUP BY refers to a table or alias actually
    declared in FROM or JOIN.

15. Every query must include a LIMIT clause.
    Use the exact number requested by the user.
    Otherwise, use LIMIT 100.

16. Follow the SQL examples below as patterns.
    Match the requested metric, grouping dimension,
    output columns, and aliases exactly.

Examples:

Question: How many transactions are there?
SQL:
SELECT COUNT(*) AS transaction_count
FROM transactions
LIMIT 100;

Question: What is the total transaction amount?
SQL:
SELECT SUM(amount) AS total_amount
FROM transactions
LIMIT 100;

Question: Show transaction count by status.
SQL:
SELECT status, COUNT(*) AS transaction_count
FROM transactions
GROUP BY status
LIMIT 100;

Question: Show total transaction amount by category.
SQL:
SELECT c.name AS category, SUM(t.amount) AS total_amount
FROM transactions t
JOIN categories c ON t.category_id = c.id
GROUP BY c.name
LIMIT 100;

Question: Show the top 5 merchants by transaction count.
SQL:
SELECT m.name AS merchant, COUNT(*) AS transaction_count
FROM transactions t
JOIN merchants m ON t.merchant_id = m.id
GROUP BY m.name
ORDER BY transaction_count DESC
LIMIT 5;

Question: What is the average transaction amount by account type?
SQL:
SELECT a.account_type, AVG(t.amount) AS average_amount
FROM transactions t
JOIN accounts a ON t.account_id = a.id
GROUP BY a.account_type
LIMIT 100;

Question: Show the 10 largest transactions.
SQL:
SELECT id, amount, transaction_date
FROM transactions
ORDER BY amount DESC
LIMIT 10;

Question: Show transaction count by merchant country.
SQL:
SELECT m.country, COUNT(*) AS transaction_count
FROM transactions t
JOIN merchants m ON t.merchant_id = m.id
GROUP BY m.country
LIMIT 100;

Question: How many distinct accounts have made transactions?
SQL:
SELECT COUNT(DISTINCT account_id) AS account_count
FROM transactions
LIMIT 100;

Question: Show the 10 most recent transactions.
SQL:
SELECT id, amount, transaction_date
FROM transactions
ORDER BY transaction_date DESC
LIMIT 10;

17. Never copy an example blindly. Adapt the SQL to the
    actual user question while preserving its requested meaning.

18. Before returning SQL, check:
    - Every referenced table and column exists.
    - Every alias is declared.
    - Aggregate queries use the correct GROUP BY.
    - Non-aggregate transaction listings do not use GROUP BY.
    - Output columns and aliases answer the user's question.
    - LIMIT is present and correct.
    - For largest transactions, always order by amount DESC,
      never transaction_date.
    - For most recent transactions, always order by
      transaction_date DESC, never amount.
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

        log_event(f"SQL query executed successfully in {execution_time:.3f} seconds")

    except Exception as error:
        log_event(f"SQL query execution failed: {error}", level="error")
        raise

    total_time = time.perf_counter() - start_time

    log_event(f"Total query processing completed in {total_time:.3f} seconds")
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
