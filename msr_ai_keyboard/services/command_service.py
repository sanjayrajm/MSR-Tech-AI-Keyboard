"""Provider-independent command orchestration with safe defaults."""
from typing import Protocol, Sequence

from msr_ai_keyboard.core.contracts import CommandRequest, CommandResponse


class CommandHandler(Protocol):
    """Interface implemented by a feature-specific command handler."""

    def can_handle(self, request: CommandRequest) -> bool:
        """Return whether this handler accepts the request."""

    def handle(self, request: CommandRequest) -> CommandResponse:
        """Process an accepted request and return a display-ready result."""


class CommandOrchestrator:
    """Dispatch requests to injected handlers without inventing AI responses.

    Handlers are injected at construction time. With no matching handler, the
    orchestrator returns an explicit not-configured result. It never performs
    system, browser, or keyboard actions by itself.
    """

    def __init__(self, handlers: Sequence[CommandHandler] = ()) -> None:
        self._handlers = tuple(handlers)

    def process(self, request: CommandRequest) -> CommandResponse:
        for handler in self._handlers:
            if handler.can_handle(request):
                response = handler.handle(request)
                if response.request_id != request.request_id:
                    raise ValueError("Handler response request ID does not match request.")
                return response

        return CommandResponse(
            status="not_configured",
            message=(
                "The command service is not connected yet. "
                "Your message was received, but no AI or system action was run."
            ),
            request_id=request.request_id,
        )
