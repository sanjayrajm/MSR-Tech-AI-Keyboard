"""Run one approved keyboard automation action outside the Qt UI thread."""
from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.automation.desktop_controller import (
    AutomationApproval,
    DesktopAutomationController,
)


class AutomationThread(QThread):
    """Execute one approved action and report completion."""

    action_finished = Signal(str)
    action_failed = Signal(str)

    def __init__(
        self,
        approval: AutomationApproval,
        controller: DesktopAutomationController | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._approval = approval
        self._controller = controller or DesktopAutomationController()

    def run(self) -> None:
        try:
            self._controller.execute(self._approval)
            self.action_finished.emit("Approved keyboard action completed.")
        except Exception as exc:
            self.action_failed.emit(str(exc))
