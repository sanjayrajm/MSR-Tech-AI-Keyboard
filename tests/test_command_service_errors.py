import logging

from msr_ai_keyboard.core.contracts import CommandRequest, CommandResponse
from msr_ai_keyboard.services.command_service import CommandOrchestrator


class BrokenHandler:
    def can_handle(self, request: CommandRequest) -> bool:
        return True

    def handle(self, request: CommandRequest) -> CommandResponse:
        raise RuntimeError("private provider detail")


def test_handler_exception_returns_safe_failure_and_logs_request_id(caplog) -> None:
    request = CommandRequest("my private command text")
    orchestrator = CommandOrchestrator([BrokenHandler()])

    with caplog.at_level(logging.ERROR, logger="msr_ai_keyboard.services"):
        response = orchestrator.process(request)

    assert response.status == "failed"
    assert response.request_id == request.request_id
    assert "could not process" in response.message.lower()
    assert "private provider detail" not in response.message
    assert request.text not in caplog.text
    failure_records = [
        record for record in caplog.records
        if getattr(record, "event", None) == "command_handler_failed"
    ]
    assert len(failure_records) == 1
    assert failure_records[0].request_id == request.request_id
    assert failure_records[0].exception_type == "RuntimeError"
