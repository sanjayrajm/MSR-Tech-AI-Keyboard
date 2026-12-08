"""Run a browser workflow outside the Qt UI thread."""
from PySide6.QtCore import QThread, Signal

from msr_ai_keyboard.browser.controller import (
    BrowserAutomationController,
    BrowserSubmissionApproval,
    BrowserWorkflow,
)


class BrowserAutomationThread(QThread):
    workflow_finished = Signal(str)
    workflow_failed = Signal(str)

    def __init__(
        self,
        workflow: BrowserWorkflow,
        controller: BrowserAutomationController | None = None,
        submission_approval: BrowserSubmissionApproval | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._workflow = workflow
        self._controller = controller or BrowserAutomationController()
        self._submission_approval = submission_approval

    def run(self) -> None:
        try:
            self.workflow_finished.emit(self._controller.run(self._workflow, self._submission_approval))
        except Exception as exc:
            self.workflow_failed.emit(str(exc))
