"""Small allowlisted keyboard automation service with explicit approval."""
from dataclasses import dataclass
from typing import Protocol


MAX_TYPED_CHARACTERS = 500
ALLOWED_KEYS = frozenset({
    "enter", "tab", "esc", "escape", "backspace", "delete",
    "up", "down", "left", "right", "home", "end",
    "pageup", "pagedown", "space",
})
ALLOWED_MODIFIERS = frozenset({"ctrl", "alt", "shift", "win"})
ALLOWED_SHORTCUT_KEYS = (ALLOWED_KEYS - {"delete", "backspace"}) | frozenset({
    "a", "c", "v", "x", "z", "y", "s", "f", "n", "w", "t",
})


class AutomationDenied(PermissionError):
    """Raised when an action has not been explicitly approved."""


class AutomationRuntimeUnavailable(RuntimeError):
    """Raised when the optional keyboard automation dependency is missing."""


class KeyboardBackend(Protocol):
    def write(self, text: str, interval: float = 0.01) -> None: ...
    def press(self, key: str) -> None: ...
    def hotkey(self, *keys: str) -> None: ...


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
        if len(normalized) < 2 or len(normalized) > 3:
            raise ValueError("A shortcut must contain two or three keys.")
        if normalized[0] not in ALLOWED_MODIFIERS:
            raise ValueError("A shortcut must begin with Ctrl, Alt, Shift, or Win.")
        if any(key not in ALLOWED_SHORTCUT_KEYS for key in normalized[1:]):
            raise ValueError("That shortcut contains a key that is not permitted.")
        return AutomationApproval(action="hotkey", payload="+".join(normalized))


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
    def _validate_mouse_approval(cls, approval: AutomationApproval) -> dict:
        import json
        try:
            data = json.loads(approval.payload)
            cls._validate_mouse_point(data["x"], data["y"], data["width"], data["height"])
        except (TypeError, ValueError, KeyError) as exc:
            raise AutomationDenied("The mouse approval payload is invalid.") from exc
        expected = {"x", "y", "width", "height"}
        if approval.action == "mouse_click":
            expected.add("button")
            if data.get("button") not in {"left", "right", "middle"}:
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
        elif approval.action in {"mouse_move", "mouse_click"}:
            data = self._validate_mouse_approval(approval)
            if approval.action == "mouse_move":
                validated = self.approve_mouse_move(data["x"], data["y"], data["width"], data["height"])
            else:
                validated = self.approve_mouse_click(data["x"], data["y"], data["width"], data["height"], data["button"])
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
            else:
                keyboard.click(data["x"], data["y"], clicks=1, button=data["button"])
        elif approval.action == "type_text":
            keyboard.write(approval.payload, interval=0.01)
        elif approval.action == "press_key":
            keyboard.press(approval.payload)
        else:
            keyboard.hotkey(*approval.payload.split("+"))
