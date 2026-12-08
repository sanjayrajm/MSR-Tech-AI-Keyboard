import pytest

from msr_ai_keyboard.automation.desktop_controller import (
    AutomationDenied,
    DesktopAutomationController,
    MAX_TYPED_CHARACTERS,
)


class FakeKeyboard:
    def __init__(self):
        self.calls = []

    def write(self, text, interval=0.01):
        self.calls.append(("write", text, interval))

    def press(self, key):
        self.calls.append(("press", key))

    def hotkey(self, *keys):
        self.calls.append(("hotkey", *keys))


def test_type_text_requires_explicit_approval_and_calls_backend():
    keyboard = FakeKeyboard()
    controller = DesktopAutomationController(keyboard)
    approval = controller.approve_text("Hello from MSR")

    controller.execute(approval)

    assert keyboard.calls == [("write", "Hello from MSR", 0.01)]


def test_type_text_rejects_empty_or_oversized_payload():
    with pytest.raises(ValueError, match="some text"):
        DesktopAutomationController.approve_text("   ")
    with pytest.raises(ValueError, match=str(MAX_TYPED_CHARACTERS)):
        DesktopAutomationController.approve_text("x" * (MAX_TYPED_CHARACTERS + 1))


def test_type_text_rejects_non_ascii_for_initial_keyboard_backend():
    with pytest.raises(ValueError, match="ASCII"):
        DesktopAutomationController.approve_text("வணக்கம்")


def test_press_key_uses_allowlist():
    keyboard = FakeKeyboard()
    controller = DesktopAutomationController(keyboard)
    controller.execute(controller.approve_key("enter"))

    assert keyboard.calls == [("press", "enter")]


def test_press_key_rejects_unlisted_key():
    with pytest.raises(ValueError, match="not in the permitted"):
        DesktopAutomationController.approve_key("f12")


def test_hotkey_accepts_restricted_shortcut():
    keyboard = FakeKeyboard()
    controller = DesktopAutomationController(keyboard)
    approval = controller.approve_hotkey("ctrl", "s")

    controller.execute(approval)

    assert keyboard.calls == [("hotkey", "ctrl", "s")]


def test_hotkey_rejects_arbitrary_key_sequences():
    with pytest.raises(ValueError):
        DesktopAutomationController.approve_hotkey("ctrl", "alt", "delete")
    with pytest.raises(ValueError):
        DesktopAutomationController.approve_hotkey("a", "b")


def test_execute_rejects_forged_action():
    controller = DesktopAutomationController(FakeKeyboard())
    with pytest.raises(AutomationDenied):
        controller.execute(type("Approval", (), {"action": "run_shell", "payload": "format"})())


def test_approval_can_only_be_used_once():
    keyboard = FakeKeyboard()
    controller = DesktopAutomationController(keyboard)
    approval = controller.approve_key("enter")

    controller.execute(approval)
    with pytest.raises(AutomationDenied, match="already been used"):
        controller.execute(approval)

    assert keyboard.calls == [("press", "enter")]


def test_hotkey_rejects_unapproved_shortcuts():
    controller = DesktopAutomationController(FakeKeyboard())
    for keys in [("ctrl", "v"), ("ctrl", "w"), ("alt", "f4"), ("win", "r")]:
        with pytest.raises(ValueError, match="approved shortcut"):
            controller.approve_hotkey(*keys)


def test_expanded_navigation_shortcuts_are_allowlisted():
    keyboard = FakeKeyboard()
    controller = DesktopAutomationController(keyboard)
    for keys in [("ctrl", "f"), ("ctrl", "l"), ("ctrl", "t"),
                 ("ctrl", "tab"), ("ctrl", "shift", "tab"), ("alt", "tab")]:
        controller.execute(controller.approve_hotkey(*keys))
    assert keyboard.calls == [
        ("hotkey", "ctrl", "f"), ("hotkey", "ctrl", "l"),
        ("hotkey", "ctrl", "t"), ("hotkey", "ctrl", "tab"),
        ("hotkey", "ctrl", "shift", "tab"), ("hotkey", "alt", "tab"),
    ]


@pytest.mark.parametrize("amount", [0, 11, -11, True, 1.5])
def test_scroll_rejects_invalid_or_unbounded_amount(amount):
    with pytest.raises(ValueError, match="integer"):
        DesktopAutomationController.approve_scroll(amount)


def test_approved_scroll_runs_once_at_current_pointer():
    keyboard = FakeKeyboard()
    keyboard.scroll = lambda amount: keyboard.calls.append(("scroll", amount))
    controller = DesktopAutomationController(keyboard)
    approval = controller.approve_scroll(-4)
    controller.execute(approval)
    assert keyboard.calls == [("scroll", -4)]
    with pytest.raises(AutomationDenied, match="already been used"):
        controller.execute(approval)


def test_forged_scroll_payload_is_rejected():
    from msr_ai_keyboard.automation.desktop_controller import AutomationApproval
    controller = DesktopAutomationController(FakeKeyboard())
    with pytest.raises(AutomationDenied):
        controller.execute(AutomationApproval("scroll", "100"))
