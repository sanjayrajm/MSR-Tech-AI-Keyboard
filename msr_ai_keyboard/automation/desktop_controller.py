"""Small allowlisted keyboard automation service with explicit approval."""
from dataclasses import dataclass
from typing import Protocol


MAX_TYPED_CHARACTERS = 500
ALLOWED_KEYS = frozenset({
    "enter", "tab", "esc", "escape", "backspace", "delete",
    "up", "down", "left", "right", "home", "end",
    "pageup", "pagedown", "space",
})
ALLOWED_SHORTCUTS = frozenset({("ctrl", "s"), ("ctrl", "f"), ("ctrl", "l"), ("ctrl", "t"), ("ctrl", "tab"), ("ctrl", "shift", "tab"), ("alt", "tab")})


class AutomationDenied(PermissionError):
    """Raised when an action has not been explicitly approved."""


class AutomationRuntimeUnavailable(RuntimeError):
    """Raised when the optional keyboard automation dependency is missing."""


class KeyboardBackend(Protocol):
    def write(self, text: str, interval: float = 0.01) -> None: ...
    def press(self, key: str) -> None: ...
    def hotkey(self, *keys: str) -> None: ...
    def scroll(self, clicks: int) -> None: ...


@dataclass(frozen=True, slots=True)
class AutomationApproval:
    """One-use approval for a specific action and payload."""

    action: str
    payload: str


class DesktopAutomationController:
    """Execute only explicitly approved, narrowly-scoped keyboard actions."""

    def __init__(self, backend: KeyboardBackend | None = None) -> None:
        self._backend = backend
        self._consumed_approvals: set[AutomationApproval] = set()

    def _keyboard(self) -> KeyboardBackend:
        if self._backend is not None:
            return self._backend
        try:
            import pyautogui
            pyautogui.FAILSAFE = True
            pyautogui.PAUSE = 0.0
        except ImportError as exc:
            raise AutomationRuntimeUnavailable(
                'Keyboard automation is optional. Install it with '
                'python -m pip install -e ".[automation]".'
            ) from exc
        return pyautogui

    @staticmethod
    def approve_text(text: str) -> AutomationApproval:
        cleaned = text
        if not cleaned or not cleaned.strip():
            raise ValueError("Type some text before requesting approval.")
        if len(cleaned) > MAX_TYPED_CHARACTERS:
            raise ValueError(f"Text is limited to {MAX_TYPED_CHARACTERS} characters per action.")
        if not cleaned.isascii():
            raise ValueError(
                "This first keyboard typing module supports ASCII text only. "
                "Unicode and Tamil input need a separate input method integration."
            )
        return AutomationApproval(action="type_text", payload=cleaned)

    @staticmethod
    def approve_key(key: str) -> AutomationApproval:
        normalized = key.strip().lower()
        if normalized not in ALLOWED_KEYS:
            raise ValueError(f"Key '{key}' is not in the permitted key list.")
        return AutomationApproval(action="press_key", payload=normalized)

    @staticmethod
    def approve_hotkey(*keys: str) -> AutomationApproval:
        normalized = tuple(key.strip().lower() for key in keys)
        if normalized not in ALLOWED_SHORTCUTS:
            raise ValueError("That shortcut is not in the approved shortcut list.")
        return AutomationApproval(action="hotkey", payload="+".join(normalized))

    @staticmethod
    def approve_scroll(amount: int) -> AutomationApproval:
        if type(amount) is not int or amount == 0 or not -10 <= amount <= 10:
            raise ValueError("Scroll amount must be an integer from -10 to -1 or 1 to 10.")
        return AutomationApproval(action="scroll", payload=str(amount))


    @staticmethod
    def _validate_mouse_point(x: int, y: int, width: int, height: int) -> None:
        if any(type(v) is not int for v in (x, y, width, height)):
            raise ValueError("Mouse coordinates and screen dimensions must be integers.")
        if width <= 0 or height <= 0 or not (0 <= x < width and 0 <= y < height):
            raise ValueError("The target coordinate is outside the captured screen.")

    @classmethod
    def approve_mouse_move(cls, x: int, y: int, width: int, height: int) -> AutomationApproval:
        import json
        cls._validate_mouse_point(x, y, width, height)
        payload = json.dumps({"x": x, "y": y, "width": width, "height": height}, sort_keys=True)
        return AutomationApproval("mouse_move", payload)

    @classmethod
    def approve_mouse_click(cls, x: int, y: int, width: int, height: int, button: str = "left") -> AutomationApproval:
        import json
        cls._validate_mouse_point(x, y, width, height)
        button = button.strip().lower()
        if button not in {"left", "right", "middle"}:
            raise ValueError("Only left, right, or middle mouse buttons are permitted.")
        payload = json.dumps({"x": x, "y": y, "width": width, "height": height, "button": button}, sort_keys=True)
        return AutomationApproval("mouse_click", payload)

    @classmethod
    def approve_mouse_drag(
        cls, start_x: int, start_y: int, end_x: int, end_y: int, width: int, height: int
    ) -> AutomationApproval:
        import json
        cls._validate_mouse_point(start_x, start_y, width, height)
        cls._validate_mouse_point(end_x, end_y, width, height)
        if (start_x, start_y) == (end_x, end_y):
            raise ValueError("Drag start and end targets must be different.")
        payload = json.dumps({
            "start_x": start_x, "start_y": start_y, "end_x": end_x, "end_y": end_y,
            "width": width, "height": height, "button": "left",
        }, sort_keys=True)
        return AutomationApproval("mouse_drag", payload)

    @classmethod
    def _validate_mouse_approval(cls, approval: AutomationApproval) -> dict:
        import json
        try:
            data = json.loads(approval.payload)
            if approval.action == "mouse_drag":
                cls._validate_mouse_point(data["start_x"], data["start_y"], data["width"], data["height"])
                cls._validate_mouse_point(data["end_x"], data["end_y"], data["width"], data["height"])
                if (data["start_x"], data["start_y"]) == (data["end_x"], data["end_y"]):
                    raise ValueError("Drag start and end targets must be different.")
            else:
                cls._validate_mouse_point(data["x"], data["y"], data["width"], data["height"])
        except (TypeError, ValueError, KeyError) as exc:
            raise AutomationDenied("The mouse approval payload is invalid.") from exc
        expected = {"start_x", "start_y", "end_x", "end_y", "width", "height", "button"} if approval.action == "mouse_drag" else {"x", "y", "width", "height"}
        if approval.action in {"mouse_click", "mouse_drag"}:
            expected.add("button")
            if data.get("button") not in ({"left"} if approval.action == "mouse_drag" else {"left", "right", "middle"}):
                raise AutomationDenied("The mouse button is not permitted.")
        if set(data) != expected:
            raise AutomationDenied("The mouse approval contains unexpected fields.")
        return data

    def execute(self, approval: AutomationApproval) -> None:
        """Execute one approval exactly once; the UI must obtain consent first."""
        if not isinstance(approval, AutomationApproval):
            raise AutomationDenied("A valid one-use approval is required.")
        if approval in self._consumed_approvals:
            raise AutomationDenied("This approval has already been used.")
        if approval.action == "type_text":
            validated = self.approve_text(approval.payload)
        elif approval.action == "press_key":
            validated = self.approve_key(approval.payload)
        elif approval.action == "hotkey":
            validated = self.approve_hotkey(*approval.payload.split("+"))
        elif approval.action == "scroll":
            try:
                amount = int(approval.payload)
            except (TypeError, ValueError) as exc:
                raise AutomationDenied("The scroll approval payload is invalid.") from exc
            try:
                validated = self.approve_scroll(amount)
            except ValueError as exc:
                raise AutomationDenied("The scroll approval payload is invalid.") from exc
        elif approval.action in {"mouse_move", "mouse_click", "mouse_drag"}:
            data = self._validate_mouse_approval(approval)
            if approval.action == "mouse_move":
                validated = self.approve_mouse_move(data["x"], data["y"], data["width"], data["height"])
            elif approval.action == "mouse_click":
                validated = self.approve_mouse_click(data["x"], data["y"], data["width"], data["height"], data["button"])
            else:
                validated = self.approve_mouse_drag(data["start_x"], data["start_y"], data["end_x"], data["end_y"], data["width"], data["height"])
        else:
            raise AutomationDenied("This desktop automation action is not supported.")
        if validated != approval:
            raise AutomationDenied("The approval does not match the requested action.")

        self._consumed_approvals.add(approval)
        keyboard = self._keyboard()
        if approval.action.startswith("mouse_"):
            data = self._validate_mouse_approval(approval)
            try:
                current_size = keyboard.size()
            except Exception as exc:
                raise AutomationRuntimeUnavailable(f"Could not verify current screen size: {exc}") from exc
            if tuple(current_size) != (data["width"], data["height"]):
                raise AutomationDenied("The screen dimensions changed after capture. Read the screen again before acting.")
            if approval.action == "mouse_move":
                keyboard.moveTo(data["x"], data["y"], duration=0.15)
            elif approval.action == "mouse_click":
                keyboard.click(data["x"], data["y"], clicks=1, button=data["button"])
            else:
                keyboard.moveTo(data["start_x"], data["start_y"], duration=0.15)
                keyboard.dragTo(data["end_x"], data["end_y"], duration=0.5, button="left")
        elif approval.action == "type_text":
            keyboard.write(approval.payload, interval=0.01)
        elif approval.action == "press_key":
            keyboard.press(approval.payload)
        elif approval.action == "scroll":
            keyboard.scroll(int(approval.payload))
        else:
            keyboard.hotkey(*approval.payload.split("+"))
