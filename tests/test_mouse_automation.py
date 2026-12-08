import pytest

from msr_ai_keyboard.automation.desktop_controller import (
    AutomationDenied,
    DesktopAutomationController,
)


class FakeMouse:
    def __init__(self, size=(1280, 720)):
        self.calls = []
        self.current_size = size

    def moveTo(self, x, y, duration=0):
        self.calls.append(("move", x, y, duration))

    def click(self, x, y, clicks=1, interval=0.0, button="left"):
        self.calls.append(("click", x, y, clicks, button))

    def size(self):
        return self.current_size


def test_approved_mouse_move_uses_only_approved_coordinates():
    mouse = FakeMouse()
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_move(300, 200, 1280, 720)
    controller.execute(approval)
    assert mouse.calls == [("move", 300, 200, 0.15)]


def test_approved_mouse_click_uses_only_approved_coordinates():
    mouse = FakeMouse()
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_click(300, 200, 1280, 720)
    controller.execute(approval)
    assert mouse.calls == [("click", 300, 200, 1, "left")]


@pytest.mark.parametrize("point", [(-1, 0), (1280, 0), (0, 720), (0, -1)])
def test_mouse_approval_rejects_coordinates_outside_screen(point):
    with pytest.raises(ValueError, match="outside"):
        DesktopAutomationController.approve_mouse_move(*point, 1280, 720)


def test_mouse_approval_rejects_unknown_button():
    with pytest.raises(ValueError, match="Only left"):
        DesktopAutomationController.approve_mouse_click(10, 10, 1280, 720, "x")


def test_mouse_click_rejects_screen_size_changed_after_capture():
    mouse = FakeMouse(size=(1920, 1080))
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_click(300, 200, 1280, 720)
    with pytest.raises(AutomationDenied, match="dimensions changed"):
        controller.execute(approval)
    assert mouse.calls == []


def test_mouse_approval_is_one_use():
    mouse = FakeMouse()
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_click(300, 200, 1280, 720)
    controller.execute(approval)
    with pytest.raises(AutomationDenied, match="already been used"):
        controller.execute(approval)


def test_mouse_payload_rejects_extra_fields():
    from msr_ai_keyboard.automation.desktop_controller import AutomationApproval

    mouse = FakeMouse()
    controller = DesktopAutomationController(mouse)
    approval = AutomationApproval(
        "mouse_click",
        '{"button":"left","height":720,"width":1280,"x":10,"y":10,"extra":1}',
    )
    with pytest.raises(AutomationDenied, match="unexpected fields"):
        controller.execute(approval)


def test_approved_drag_uses_exact_source_and_destination():
    class DragMouse(FakeMouse):
        def dragTo(self, x, y, duration=0, button="left"):
            self.calls.append(("drag", x, y, duration, button))
    mouse = DragMouse()
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_drag(100, 120, 500, 450, 1280, 720)
    controller.execute(approval)
    assert mouse.calls == [
        ("move", 100, 120, 0.15),
        ("drag", 500, 450, 0.5, "left"),
    ]


@pytest.mark.parametrize("points", [
    (-1, 10, 20, 30), (10, 10, 1280, 30), (10, 10, 20, 720),
    (50, 50, 50, 50),
])
def test_drag_rejects_invalid_or_identical_points(points):
    with pytest.raises(ValueError):
        DesktopAutomationController.approve_mouse_drag(*points, 1280, 720)


def test_drag_rejects_screen_size_change_and_is_one_use():
    mouse = FakeMouse(size=(1920, 1080))
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_drag(10, 20, 300, 400, 1280, 720)
    with pytest.raises(AutomationDenied, match="dimensions changed"):
        controller.execute(approval)
    assert mouse.calls == []


def test_drag_payload_rejects_extra_fields():
    from msr_ai_keyboard.automation.desktop_controller import AutomationApproval
    controller = DesktopAutomationController(FakeMouse())
    payload = '{"button":"left","end_x":30,"end_y":40,"height":720,"start_x":10,"start_y":20,"width":1280,"extra":true}'
    with pytest.raises(AutomationDenied, match="unexpected fields"):
        controller.execute(AutomationApproval("mouse_drag", payload))


def test_drag_approval_can_only_be_used_once():
    class DragMouse(FakeMouse):
        def dragTo(self, x, y, duration=0, button="left"):
            self.calls.append(("drag", x, y, duration, button))
    mouse = DragMouse()
    controller = DesktopAutomationController(mouse)
    approval = controller.approve_mouse_drag(20, 30, 400, 500, 1280, 720)
    controller.execute(approval)
    with pytest.raises(AutomationDenied, match="already been used"):
        controller.execute(approval)
    assert mouse.calls == [
        ("move", 20, 30, 0.15),
        ("drag", 400, 500, 0.5, "left"),
    ]


def test_drag_payload_rejects_non_left_button():
    from msr_ai_keyboard.automation.desktop_controller import AutomationApproval
    controller = DesktopAutomationController(FakeMouse())
    payload = '{"button":"right","end_x":30,"end_y":40,"height":720,"start_x":10,"start_y":20,"width":1280}'
    with pytest.raises(AutomationDenied, match="button is not permitted"):
        controller.execute(AutomationApproval("mouse_drag", payload))
