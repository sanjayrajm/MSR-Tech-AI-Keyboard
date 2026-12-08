import pytest

from msr_ai_keyboard.automation.brightness_controller import (
    BrightnessApproval,
    BrightnessError,
    BrightnessState,
    WindowsBrightnessController,
)


class FakeBrightness:
    def __init__(self, current=40, levels=(0, 20, 40, 60, 80, 100)):
        self.current = current
        self.levels = levels
        self.applied = []

    def read(self):
        return BrightnessState(self.current, self.levels)

    def set(self, level):
        self.applied.append(level)
        self.current = level


def test_reads_current_level_and_supported_levels():
    provider = FakeBrightness()
    state = WindowsBrightnessController(provider).read_state()
    assert state == BrightnessState(40, (0, 20, 40, 60, 80, 100))


def test_approval_and_apply_changes_only_requested_level():
    provider = FakeBrightness()
    controller = WindowsBrightnessController(provider)
    approval = controller.approve(60)
    controller.apply(approval)
    assert provider.applied == [60]
    assert provider.current == 60


def test_approval_is_one_use():
    provider = FakeBrightness()
    controller = WindowsBrightnessController(provider)
    approval = controller.approve(60)
    controller.apply(approval)
    with pytest.raises(BrightnessError, match="already been used"):
        controller.apply(approval)


@pytest.mark.parametrize("target", [-1, 101, True, 50.5, "60"])
def test_rejects_invalid_brightness_target(target):
    controller = WindowsBrightnessController(FakeBrightness())
    with pytest.raises(ValueError):
        controller.approve(target)


def test_rejects_unsupported_brightness_level():
    controller = WindowsBrightnessController(FakeBrightness())
    with pytest.raises(ValueError, match="not report"):
        controller.approve(55)


def test_rejects_unchanged_brightness():
    controller = WindowsBrightnessController(FakeBrightness())
    with pytest.raises(ValueError, match="already"):
        controller.approve(40)


def test_rejects_stale_approval_if_brightness_changed():
    provider = FakeBrightness()
    controller = WindowsBrightnessController(provider)
    approval = controller.approve(60)
    provider.current = 80
    with pytest.raises(BrightnessError, match="changed after approval"):
        controller.apply(approval)
    assert provider.applied == []


def test_rejects_forged_or_invalid_approval():
    controller = WindowsBrightnessController(FakeBrightness())
    with pytest.raises(BrightnessError, match="valid one-use"):
        controller.apply(BrightnessApproval(40, 99))
