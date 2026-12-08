import io
import json
import logging

from msr_ai_keyboard.core.logging_config import JsonFormatter, configure_logging


def test_json_formatter_includes_standard_and_context_fields() -> None:
    record = logging.LogRecord(
        name="msr_ai_keyboard.services",
        level=logging.INFO,
        pathname=__file__,
        lineno=12,
        msg="Command processed",
        args=(),
        exc_info=None,
    )
    record.event = "command_processed"
    record.request_id = "request-123"
    record.command_status = "completed"

    payload = json.loads(JsonFormatter().format(record))

    assert payload["level"] == "INFO"
    assert payload["message"] == "Command processed"
    assert payload["event"] == "command_processed"
    assert payload["request_id"] == "request-123"
    assert payload["command_status"] == "completed"
    assert "timestamp" in payload


def test_configure_logging_adds_one_handler_and_does_not_duplicate() -> None:
    logger = logging.getLogger("msr_ai_keyboard")
    old_handlers = logger.handlers[:]
    try:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)

        first_stream = io.StringIO()
        first = configure_logging(stream=first_stream)
        second = configure_logging(stream=io.StringIO())

        assert first is second
        assert len(logger.handlers) == 1
        first.info("ready", extra={"event": "startup"})
        assert json.loads(first_stream.getvalue())["event"] == "startup"
    finally:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()
        for handler in old_handlers:
            logger.addHandler(handler)
