PREDEFINED_QUERIES = {
    "Total spending by category": """
        SELECT c.name AS category,
               SUM(t.amount) AS total_amount
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        GROUP BY c.name
        ORDER BY total_amount DESC
        LIMIT 100;
    """,
    "Monthly transaction volume trend": """
        SELECT DATE_TRUNC('month', transaction_date) AS month,
               COUNT(*) AS transaction_count
        FROM transactions
        GROUP BY DATE_TRUNC('month', transaction_date)
        ORDER BY month
        LIMIT 100;
    """,
    "Top 5 merchants by revenue": """
        SELECT m.name AS merchant,
               SUM(t.amount) AS total_revenue
        FROM transactions t
        JOIN merchants m ON t.merchant_id = m.id
        GROUP BY m.name
        ORDER BY total_revenue DESC
        LIMIT 5;
    """,
    "Average transaction amount by account type": """
        SELECT a.account_type,
               AVG(t.amount) AS average_amount
        FROM transactions t
        JOIN accounts a ON t.account_id = a.id
        GROUP BY a.account_type
        ORDER BY average_amount DESC
        LIMIT 100;
    """,
    "Total number of transactions by status": """
        SELECT status,
               COUNT(*) AS transaction_count
        FROM transactions
        GROUP BY status
        ORDER BY transaction_count DESC
        LIMIT 100;
    """,
    "Top 10 merchants by transaction count": """
        SELECT m.name AS merchant,
               COUNT(*) AS transaction_count
        FROM transactions t
        JOIN merchants m ON t.merchant_id = m.id
        GROUP BY m.name
        ORDER BY transaction_count DESC
        LIMIT 10;
    """,
    "Average transaction amount by category": """
        SELECT c.name AS category,
               AVG(t.amount) AS average_amount
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        GROUP BY c.name
        ORDER BY average_amount DESC
        LIMIT 100;
    """,
    "Show the 10 largest transactions": """
        SELECT id, amount, transaction_date
        FROM transactions
        ORDER BY amount DESC
        LIMIT 10;
    """,
    "Total transaction amount by merchant country": """
        SELECT m.country,
               SUM(t.amount) AS total_amount
        FROM transactions t
        JOIN merchants m ON t.merchant_id = m.id
        GROUP BY m.country
        ORDER BY total_amount DESC
        LIMIT 100;
    """,
    "Show the 10 most recent transactions": """
        SELECT id, amount, transaction_date
        FROM transactions
        ORDER BY transaction_date DESC
        LIMIT 10;
    """,
}
