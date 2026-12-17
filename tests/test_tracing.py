from app.observability.tracing import log_event, logger


def test_logger_exists():
    assert logger.name == "nl2sql_copilot"


def test_log_event(caplog):
    caplog.set_level("INFO", logger="nl2sql_copilot")

    log_event("SQL query generated")

    assert "SQL query generated" in caplog.text
