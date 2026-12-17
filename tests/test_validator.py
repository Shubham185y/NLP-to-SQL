from app.safety.validator import validate_sql


def test_valid_select_query():
    is_valid, _message = validate_sql("SELECT COUNT(*) FROM transactions LIMIT 100")

    assert is_valid is True


def test_reject_insert_query():
    is_valid, _message = validate_sql("INSERT INTO transactions (amount) VALUES (100)")

    assert is_valid is False


def test_reject_multiple_statements():
    is_valid, _message = validate_sql("SELECT * FROM transactions; DROP TABLE accounts")

    assert is_valid is False


def test_reject_unauthorized_table():
    is_valid, _message = validate_sql("SELECT * FROM users")

    assert is_valid is False


def test_reject_query_without_limit():
    is_valid, _message = validate_sql("SELECT * FROM transactions")

    assert is_valid is False


def test_reject_limit_above_maximum():
    is_valid, _message = validate_sql("SELECT * FROM transactions LIMIT 1001")

    assert is_valid is False


def test_accept_query_with_valid_limit():
    is_valid, _message = validate_sql("SELECT * FROM transactions LIMIT 500")

    assert is_valid is True


def test_reject_select_into():
    is_valid, _message = validate_sql(
        "SELECT * INTO new_table FROM transactions LIMIT 10"
    )

    assert is_valid is False


def test_reject_select_for_update():
    is_valid, _message = validate_sql("SELECT * FROM transactions LIMIT 10 FOR UPDATE")

    assert is_valid is False


def test_reject_pg_sleep():
    is_valid, _message = validate_sql("SELECT pg_sleep(10) FROM transactions LIMIT 1")

    assert is_valid is False


def test_reject_nextval():
    is_valid, _message = validate_sql("SELECT nextval('transaction_id_seq') LIMIT 1")

    assert is_valid is False


def test_reject_setval():
    is_valid, _message = validate_sql(
        "SELECT setval('transaction_id_seq', 100) LIMIT 1"
    )

    assert is_valid is False


def test_reject_select_for_share():
    is_valid, _message = validate_sql("SELECT * FROM transactions LIMIT 10 FOR SHARE")

    assert is_valid is False


def test_reject_select_for_no_key_update():
    is_valid, _message = validate_sql(
        "SELECT * FROM transactions LIMIT 10 FOR NO KEY UPDATE"
    )

    assert is_valid is False


def test_reject_select_for_key_share():
    is_valid, _message = validate_sql(
        "SELECT * FROM transactions LIMIT 10 FOR KEY SHARE"
    )

    assert is_valid is False


def test_reject_pg_advisory_lock():
    is_valid, _message = validate_sql("SELECT pg_advisory_lock(123) LIMIT 1")

    assert is_valid is False


def test_reject_non_public_schema():
    sql = "SELECT * FROM pg_catalog.pg_tables LIMIT 10"

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Only the public schema is allowed."


def test_accept_public_schema_table():
    sql = "SELECT * FROM public.transactions LIMIT 10"

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_unqualified_table():
    sql = "SELECT * FROM transactions LIMIT 10"

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_reject_unauthorized_table_in_subquery():
    sql = """
    SELECT *
    FROM (
        SELECT * FROM pg_catalog.pg_tables
    ) AS t
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Only the public schema is allowed."


def test_accept_join_between_allowed_tables():
    sql = """
    SELECT t.amt, m.merchant
    FROM transactions AS t
    JOIN merchants AS m ON t.merchant_id = m.id
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_reject_join_with_unauthorized_table():
    sql = """
    SELECT t.amt
    FROM transactions AS t
    JOIN pg_catalog.pg_tables AS p ON TRUE
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Only the public schema is allowed."


def test_reject_locking_clause_in_subquery():
    sql = """
    SELECT *
    FROM (
        SELECT * FROM transactions FOR UPDATE
    ) AS t
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "SELECT locking clauses are not allowed."


def test_reject_select_into_in_subquery():
    sql = """
    SELECT *
    FROM (
        SELECT * INTO temp_transactions
        FROM transactions
    ) AS t
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "SELECT INTO is not allowed."


def test_reject_pg_sleep_in_subquery():
    sql = """
    SELECT *
    FROM (
        SELECT pg_sleep(10) AS result
    ) AS t
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Blocked functions: pg_sleep"


def test_reject_schema_qualified_pg_sleep():
    sql = """
    SELECT pg_catalog.pg_sleep(10)
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Blocked functions: pg_sleep"


def test_accept_schema_qualified_count():
    sql = """
    SELECT pg_catalog.count(*)
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_row_number_window_function():
    sql = """
    SELECT
        transaction_id,
        ROW_NUMBER() OVER (ORDER BY transaction_id) AS row_num
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_rank_window_function():
    sql = """
    SELECT
        transaction_id,
        RANK() OVER (ORDER BY amt DESC) AS transaction_rank
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_dense_rank_window_function():
    sql = """
    SELECT
        transaction_id,
        DENSE_RANK() OVER (ORDER BY amt DESC) AS transaction_rank
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_lag_window_function():
    sql = """
    SELECT
        amt,
        LAG(amt) OVER (ORDER BY trans_date) AS previous_amount
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_current_date():
    sql = """
    SELECT CURRENT_DATE
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_current_timestamp():
    sql = """
    SELECT CURRENT_TIMESTAMP
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_accept_date_trunc():
    sql = """
    SELECT DATE_TRUNC('month', trans_date)
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."


def test_reject_generate_series():
    sql = """
    SELECT *
    FROM generate_series(1, 100) AS numbers
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Unapproved functions: exploding_generate_series"


def test_reject_unknown_function():
    sql = """
    SELECT unknown_custom_function(amt)
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert "Unapproved functions" in message


def test_reject_unapproved_pg_function():
    sql = """
    SELECT pg_backend_pid()
    FROM transactions
    LIMIT 10
    """

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert "Unapproved functions" in message


def test_reject_unexpected_schema_qualified_function():
    sql = "SELECT public.count(*) FROM transactions LIMIT 10"

    is_valid, message = validate_sql(sql)

    assert is_valid is False
    assert message == "Only pg_catalog-qualified functions are allowed."


def test_accept_pg_catalog_qualified_count():
    sql = "SELECT pg_catalog.count(*) FROM transactions LIMIT 10"

    is_valid, message = validate_sql(sql)

    assert is_valid is True
    assert message == "SQL query is valid."
