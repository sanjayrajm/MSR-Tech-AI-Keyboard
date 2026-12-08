"""Provider-independent command orchestration with safe defaults."""
import logging
from typing import Protocol, Sequence

from msr_ai_keyboard.core.contracts import CommandRequest, CommandResponse


class CommandHandler(Protocol):
    """Interface implemented by a feature-specific command handler."""

    def can_handle(self, request: CommandRequest) -> bool:
        """Return whether this handler accepts the request."""

    def handle(self, request: CommandRequest) -> CommandResponse:
        """Process an accepted request and return a display-ready result."""


class CommandOrchestrator:
    """Dispatch requests and convert handler failures into safe responses.

    The orchestrator never performs system, browser, or keyboard actions by
    itself. Side-effecting handlers must implement their own confirmation gate.
    """

    def __init__(
        self,
        handlers: Sequence[CommandHandler] = (),
        logger: logging.Logger | None = None,
    ) -> None:
        self._handlers = tuple(handlers)
        self._logger = logger or logging.getLogger("msr_ai_keyboard.services")

    def process(self, request: CommandRequest) -> CommandResponse:
        for handler in self._handlers:
            try:
                if not handler.can_handle(request):
                    continue
                response = handler.handle(request)
                if response.request_id != request.request_id:
                    raise ValueError("Handler response request ID does not match request.")
                self._logger.info(
                    "Command handled",
                    extra={
                        "event": "command_handled",
                        "request_id": request.request_id,
                        "command_status": response.status,
                    },
                )
                return response
            except Exception as exc:
                self._logger.error(
                    "Command handler failed",
                    extra={
                        "event": "command_handler_failed",
                        "request_id": request.request_id,
                        "command_status": "failed",
                    },
                    exc_info=(type(exc), exc, exc.__traceback__),
                )
                return CommandResponse(
                    status="failed",
                    message=(
                        "I could not process that command because an internal "
                        "service error occurred. No action was completed."
                    ),
                    request_id=request.request_id,
                )

        self._logger.info(
            "No command handler configured",
            extra={
                "event": "command_not_configured",
                "request_id": request.request_id,
                "command_status": "not_configured",
            },
        )
        return CommandResponse(
            status="not_configured",
            message=(
                "The command service is not connected yet. "
                "Your message was received, but no AI or system action was run."
            ),
            request_id=request.request_id,
        )
