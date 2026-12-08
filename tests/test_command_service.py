from dataclasses import dataclass

from msr_ai_keyboard.core.contracts import CommandRequest, CommandResponse
from msr_ai_keyboard.services.command_service import CommandOrchestrator


def test_command_request_trims_text_and_sets_id() -> None:
    request = CommandRequest("  Open Chrome  ")
    assert request.text == "Open Chrome"
    assert request.request_id
    assert request.created_at.tzinfo is not None


def test_command_request_rejects_blank_text() -> None:
    import pytest

    with pytest.raises(ValueError, match="cannot be empty"):
        CommandRequest("   ")


@dataclass
class EchoHandler:
    def can_handle(self, request: CommandRequest) -> bool:
        return request.text.startswith("echo:")

    def handle(self, request: CommandRequest) -> CommandResponse:
        return CommandResponse(
            status="completed",
            message=request.text.removeprefix("echo:").strip(),
            request_id=request.request_id,
        )


def test_orchestrator_dispatches_to_matching_handler() -> None:
    orchestrator = CommandOrchestrator([EchoHandler()])
    request = CommandRequest("echo: Vanakkam")
    response = orchestrator.process(request)
    assert response.status == "completed"
    assert response.message == "Vanakkam"
    assert response.request_id == request.request_id


def test_orchestrator_returns_explicit_not_configured_result() -> None:
    request = CommandRequest("Open Chrome")
    response = CommandOrchestrator().process(request)
    assert response.status == "not_configured"
    assert response.requires_confirmation is False
    assert "no AI or system action was run" in response.message


def test_orchestrator_returns_safe_failure_for_mismatched_handler_request_id() -> None:
    class InvalidHandler:
        def can_handle(self, request: CommandRequest) -> bool:
            return True

        def handle(self, request: CommandRequest) -> CommandResponse:
            return CommandResponse(
                status="completed",
                message="Done",
                request_id="different-id",
            )

    response = CommandOrchestrator([InvalidHandler()]).process(CommandRequest("Test"))
    assert response.status == "failed"
    assert "could not process" in response.message.lower()
