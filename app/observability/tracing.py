import logging

logger = logging.getLogger("nl2sql_copilot")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


def log_event(message: str, level: str = "info") -> None:
    """Log an application event at the specified level."""

    log_method = getattr(logger, level, logger.info)
    log_method(message)
