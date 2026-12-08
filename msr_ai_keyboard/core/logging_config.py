"""Structured logging setup for the desktop application."""
import json
import logging
import sys
from datetime import datetime, timezone
from typing import TextIO


class JsonFormatter(logging.Formatter):
    """Format log records as one JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in ("event", "request_id", "command_status"):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            exception = record.exc_info[1]
            payload["exception_type"] = type(exception).__name__ if exception else "Unknown"
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(
    level: int = logging.INFO,
    stream: TextIO | None = None,
) -> logging.Logger:
    """Configure the application logger once and return it.

    Command text and exception messages are deliberately not added as structured
    fields, helping prevent accidental disclosure of user-entered content.
    """
    logger = logging.getLogger("msr_ai_keyboard")
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler(stream or sys.stderr)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)

    return logger
