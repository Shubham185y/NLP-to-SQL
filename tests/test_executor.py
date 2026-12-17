from unittest.mock import MagicMock, patch

import pytest

from app.db.executor import execute_query


def test_execute_valid_query():
    result = execute_query("SELECT COUNT(*) AS total FROM transactions LIMIT 10")

    assert result[0]["total"] == 1296675


def test_reject_unsafe_query():
    with pytest.raises(ValueError, match="Only SELECT queries are allowed"):
        execute_query("DELETE FROM transactions LIMIT 10")


def test_reject_expensive_query():
    expensive_sql = "SELECT COUNT(*) FROM transactions LIMIT 10"

    with pytest.raises(ValueError, match="Query is too expensive"):
        from unittest.mock import patch

        with patch(
            "app.db.executor.MAX_QUERY_COST",
            0,
        ):
            execute_query(expensive_sql)


def test_execute_query_sets_read_only_and_timeout():
    connection = MagicMock()
    connection.__enter__.return_value = connection

    explain_result = MagicMock()
    explain_result.scalar_one.return_value = [{"Plan": {"Total Cost": 1}}]

    query_result = MagicMock()
    query_result.mappings.return_value.all.return_value = []

    connection.execute.side_effect = [
        MagicMock(),  # SET LOCAL statement_timeout
        explain_result,
        query_result,
    ]

    with patch(
        "app.db.executor.engine.connect",
        return_value=connection,
    ):
        execute_query("SELECT COUNT(*) FROM transactions LIMIT 10")

    connection.begin.assert_called_once()
    connection.exec_driver_sql.assert_called_once_with("SET TRANSACTION READ ONLY")

    executed_sql = [str(call.args[0]) for call in connection.execute.call_args_list]

    assert "SET LOCAL statement_timeout = '5s'" in executed_sql
    assert connection.execute.call_count == 3
