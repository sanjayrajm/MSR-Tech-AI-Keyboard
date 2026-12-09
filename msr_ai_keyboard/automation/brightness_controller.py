"""Windows laptop-panel brightness with capability checks and one-use approval.

This implementation uses the Windows WMI monitor brightness interface. It does
not invoke PowerShell, shell commands, or third-party display utilities.
"""
from dataclasses import dataclass
import os
from typing import Protocol


class BrightnessError(RuntimeError):
    """Raised when the display does not expose a usable brightness interface."""


@dataclass(frozen=True, slots=True)
class BrightnessState:
    current: int
    supported_levels: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class BrightnessApproval:
    previous_level: int
    target_level: int


class BrightnessProvider(Protocol):
    def read(self) -> BrightnessState: ...
    def set(self, level: int) -> None: ...


class _WindowsWmiProvider:
    def __init__(self) -> None:
        if os.name != "nt":
            raise BrightnessError("Windows display brightness control is available only on Windows.")
        try:
            import wmi
            self._connection = wmi.WMI(namespace="wmi")
        except Exception as exc:
            raise BrightnessError(
                "Windows WMI brightness support is unavailable. Install the optional "
                "'brightness' dependencies and check whether this display exposes "
                "WMI brightness controls."
            ) from exc

    def _interfaces(self):
        try:
            monitors = list(self._connection.WmiMonitorBrightness())
            methods = list(self._connection.WmiMonitorBrightnessMethods())
        except Exception as exc:
            raise BrightnessError(f"Could not query Windows display brightness: {exc}") from exc
        if not monitors or not methods:
            raise BrightnessError(
                "No WMI-controlled brightness display was detected. This monitor may "
                "not expose brightness control through Windows WMI."
            )
        return monitors[0], methods[0]

    def read(self) -> BrightnessState:
        monitor, _ = self._interfaces()
        try:
            current = int(monitor.CurrentBrightness)
            levels = tuple(sorted({int(value) for value in monitor.Level}))
        except (AttributeError, TypeError, ValueError) as exc:
            raise BrightnessError("Windows returned incomplete brightness capability data.") from exc
        if not levels or any(level < 0 or level > 100 for level in levels):
            raise BrightnessError("Windows returned an invalid supported brightness range.")
        if current < 0 or current > 100:
            raise BrightnessError("Windows returned an invalid current brightness level.")
        return BrightnessState(current, levels)

    def set(self, level: int) -> None:
        _, methods = self._interfaces()
        try:
            methods.WmiSetBrightness(Timeout=1, Brightness=int(level))
        except Exception as exc:
            raise BrightnessError(f"Windows could not change display brightness: {exc}") from exc


class WindowsBrightnessController:
    """Reads supported WMI levels and applies only an explicitly approved change."""

    def __init__(self, provider: BrightnessProvider | None = None) -> None:
        self._provider = provider or _WindowsWmiProvider()
        self._used: set[BrightnessApproval] = set()
        self._issued: set[BrightnessApproval] = set()

    def read_state(self) -> BrightnessState:
        state = self._provider.read()
        if not isinstance(state, BrightnessState):
            raise BrightnessError("Brightness provider returned an invalid state.")
        return state

    def approve(self, target_level: int) -> BrightnessApproval:
        if type(target_level) is not int or not 0 <= target_level <= 100:
            raise ValueError("Brightness must be a whole number from 0 to 100.")
        state = self.read_state()
        if target_level not in state.supported_levels:
            raise ValueError("This display does not report that brightness level as supported.")
        if target_level == state.current:
            raise ValueError("The display is already at that brightness level.")
        approval = BrightnessApproval(state.current, target_level)
        self._issued.add(approval)
        return approval

    def apply(self, approval: BrightnessApproval) -> None:
        if not isinstance(approval, BrightnessApproval):
            raise BrightnessError("A valid one-use brightness approval is required.")
        if approval in self._used:
            raise BrightnessError("This brightness approval has already been used.")
        if approval not in self._issued:
            raise BrightnessError("A valid one-use brightness approval is required.")
        state = self.read_state()
        if state.current != approval.previous_level:
            raise BrightnessError(
                "Brightness changed after approval. Read the current level and approve again."
            )
        if approval.target_level not in state.supported_levels:
            raise BrightnessError("The approved brightness level is no longer supported.")
        self._used.add(approval)
        self._provider.set(approval.target_level)
