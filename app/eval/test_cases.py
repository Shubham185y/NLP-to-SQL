TEST_CASES = [
    {
        "question": "How many transactions are there?",
        "expected_sql": """
            SELECT COUNT(*) AS transaction_count
            FROM transactions
            LIMIT 10
        """,
    },
    {
        "question": "What is the total transaction amount?",
        "expected_sql": """
            SELECT SUM(amount) AS total_amount
            FROM transactions
            LIMIT 10
        """,
    },
    {
        "question": "Show transaction count by status",
        "expected_sql": """
            SELECT status, COUNT(*) AS transaction_count
            FROM transactions
            GROUP BY status
            LIMIT 100
        """,
    },
    {
        "question": "Show total transaction amount by category",
        "expected_sql": """
            SELECT c.name AS category,
                   SUM(t.amount) AS total_amount
            FROM transactions t
            JOIN categories c ON t.category_id = c.id
            GROUP BY c.name
            LIMIT 100
        """,
    },
    {
        "question": "Show the top 5 merchants by transaction count",
        "expected_sql": """
            SELECT m.name AS merchant,
                   COUNT(*) AS transaction_count
            FROM transactions t
            JOIN merchants m ON t.merchant_id = m.id
            GROUP BY m.name
            ORDER BY transaction_count DESC
            LIMIT 5
        """,
    },
    {
        "question": "What is the average transaction amount by account type?",
        "expected_sql": """
            SELECT a.account_type,
                   AVG(t.amount) AS average_amount
            FROM transactions t
            JOIN accounts a ON t.account_id = a.id
            GROUP BY a.account_type
            LIMIT 100
        """,
    },
    {
        "question": "Show the 10 largest transactions",
        "expected_sql": """
            SELECT id, amount
            FROM transactions
            ORDER BY amount DESC
            LIMIT 10
        """,
    },
    {
        "question": "Show transaction count by merchant country",
        "expected_sql": """
            SELECT m.country,
                   COUNT(*) AS transaction_count
            FROM transactions t
            JOIN merchants m ON t.merchant_id = m.id
            GROUP BY m.country
            LIMIT 100
        """,
    },
    {
        "question": "How many distinct accounts have made transactions?",
        "expected_sql": """
            SELECT COUNT(DISTINCT account_id) AS account_count
            FROM transactions
            LIMIT 10
        """,
    },
    {
        "question": "Show the 10 most recent transactions",
        "expected_sql": """
            SELECT id, amount, transaction_date
            FROM transactions
            ORDER BY transaction_date DESC
            LIMIT 10
        """,
    },
]
