"""Explicit, local-only screen capture and OCR helpers.

Screen capture is never started automatically. The caller must invoke read_screen
from a user-triggered workflow. OCR text is untrusted screen content.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import shutil
from typing import Any, Callable


class ScreenReaderRuntimeUnavailable(RuntimeError):
    """Raised when the optional screen capture or OCR runtime is unavailable."""


@dataclass(frozen=True, slots=True)
class ScreenTextBlock:
    text: str
    x: int
    y: int
    width: int
    height: int
    confidence: float

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)


@dataclass(frozen=True, slots=True)
class ScreenReadResult:
    width: int
    height: int
    blocks: tuple[ScreenTextBlock, ...]

    @property
    def text(self) -> str:
        return "\n".join(block.text for block in self.blocks)


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())


def find_screen_text(result: ScreenReadResult, query: str) -> tuple[ScreenTextBlock, ...]:
    """Find OCR lines containing the requested visible label, without clicking."""
    needle = _normalize(query)
    if not needle:
        raise ValueError("Enter the text to locate on the screen.")
    return tuple(block for block in result.blocks if needle in _normalize(block.text))


class LocalScreenReader:
    """Capture the visible desktop and extract OCR line boxes on this computer."""

    def __init__(
        self,
        *,
        capture: Callable[[], Any] | None = None,
        ocr: Callable[[Any], dict[str, list[Any]]] | None = None,
        minimum_confidence: float = 30.0,
    ) -> None:
        self._capture = capture
        self._ocr = ocr
        self._minimum_confidence = minimum_confidence

    def _capture_screen(self):
        if self._capture is not None:
            return self._capture()
        try:
            import pyautogui
        except ImportError as exc:
            raise ScreenReaderRuntimeUnavailable(
                'Screen capture is optional. Install it with '
                'python -m pip install -e ".[screen]".'
            ) from exc
        try:
            return pyautogui.screenshot()
        except Exception as exc:
            raise ScreenReaderRuntimeUnavailable(
                f"Windows screen capture failed: {exc}"
            ) from exc

    def _read_ocr_data(self, image):
        if self._ocr is not None:
            return self._ocr(image)
        try:
            import pytesseract
            from pytesseract import Output
        except ImportError as exc:
            raise ScreenReaderRuntimeUnavailable(
                'Local OCR is optional. Install it with '
                'python -m pip install -e ".[screen]".'
            ) from exc

        configured = os.environ.get("TESSERACT_CMD")
        if configured:
            pytesseract.pytesseract.tesseract_cmd = configured
        executable = pytesseract.pytesseract.tesseract_cmd
        if not shutil.which(executable) and not os.path.isfile(executable):
            raise ScreenReaderRuntimeUnavailable(
                "Tesseract OCR was not found. Install the Windows Tesseract OCR "
                "application and add it to PATH, or set TESSERACT_CMD."
            )
        try:
            return pytesseract.image_to_data(
                image, output_type=Output.DICT, config="--psm 6", timeout=20
            )
        except Exception as exc:
            raise ScreenReaderRuntimeUnavailable(f"Local OCR failed: {exc}") from exc

    def read_screen(self) -> ScreenReadResult:
        image = self._capture_screen()
        width, height = image.size
        data = self._read_ocr_data(image)
        required = ("text", "left", "top", "width", "height", "conf")
        if any(key not in data for key in required):
            raise ValueError("OCR returned incomplete coordinate data.")

        count = len(data["text"])
        defaults = {
            "block_num": [0] * count,
            "par_num": [0] * count,
            "line_num": list(range(count)),
        }
        lines: dict[tuple[int, int, int], list[tuple[str, int, int, int, int, float]]] = {}
        for index in range(count):
            text = str(data["text"][index]).strip()
            if not text:
                continue
            try:
                confidence = float(data["conf"][index])
                x = int(data["left"][index])
                y = int(data["top"][index])
                box_width = int(data["width"][index])
                box_height = int(data["height"][index])
                key = (
                    int(data.get("block_num", defaults["block_num"])[index]),
                    int(data.get("par_num", defaults["par_num"])[index]),
                    int(data.get("line_num", defaults["line_num"])[index]),
                )
            except (TypeError, ValueError, IndexError):
                continue
            if (\n                confidence < self._minimum_confidence\n                or box_width <= 0\n                or box_height <= 0\n                or x < 0\n                or y < 0\n                or x + box_width > width\n                or y + box_height > height\n            ):
                continue
            lines.setdefault(key, []).append(
                (text, x, y, box_width, box_height, confidence)
            )

        blocks = []
        for words in lines.values():
            words.sort(key=lambda item: item[1])
            line_text = " ".join(item[0] for item in words)
            left = min(item[1] for item in words)
            top = min(item[2] for item in words)
            right = max(item[1] + item[3] for item in words)
            bottom = max(item[2] + item[4] for item in words)
            confidence = sum(item[5] for item in words) / len(words)
            blocks.append(
                ScreenTextBlock(
                    text=line_text,
                    x=left,
                    y=top,
                    width=right - left,
                    height=bottom - top,
                    confidence=confidence,
                )
            )
        return ScreenReadResult(width=width, height=height, blocks=tuple(blocks))
