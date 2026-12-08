import pytest

from msr_ai_keyboard.vision.screen_reader import (
    LocalScreenReader,
    ScreenReadResult,
    ScreenReaderRuntimeUnavailable,
    ScreenTextBlock,
    find_screen_text,
)


class FakeImage:
    size = (1280, 720)


def fake_ocr_data():
    return {
        "text": ["", "Download", "Only", "Cancel", "noise", "outside"],
        "left": [0, 100, 190, 500, 600, 1400],
        "top": [0, 200, 200, 400, 500, 10],
        "width": [0, 80, 35, 60, 40, 40],
        "height": [0, 20, 20, 22, 10, 10],
        "conf": ["-1", "95", "90", "88", "10", "99"],
        "block_num": [0, 1, 1, 2, 3, 4],
        "par_num": [0, 1, 1, 1, 1, 1],
        "line_num": [0, 1, 1, 1, 1, 1],
    }


def test_screen_reader_groups_words_and_returns_bounding_box():
    reader = LocalScreenReader(
        capture=FakeImage,
        ocr=lambda image: fake_ocr_data(),
    )

    result = reader.read_screen()

    assert (result.width, result.height) == (1280, 720)
    assert len(result.blocks) == 2
    download = result.blocks[0]
    assert download.text == "Download Only"
    assert (download.x, download.y, download.width, download.height) == (100, 200, 125, 20)
    assert download.center == (162, 210)


def test_find_screen_text_matches_case_and_whitespace_insensitively():
    result = ScreenReadResult(
        width=1280,
        height=720,
        blocks=(
            ScreenTextBlock("Download   Only", 100, 200, 125, 20, 95),
            ScreenTextBlock("Cancel", 500, 400, 60, 22, 88),
        ),
    )

    matches = find_screen_text(result, "  DOWNLOAD only ")

    assert len(matches) == 1
    assert matches[0].center == (162, 210)


def test_find_screen_text_requires_a_non_empty_query():
    result = ScreenReadResult(100, 100, ())
    with pytest.raises(ValueError, match="text to locate"):
        find_screen_text(result, "  ")


def test_screen_reader_rejects_incomplete_ocr_data():
    reader = LocalScreenReader(capture=FakeImage, ocr=lambda image: {"text": []})

    with pytest.raises(ValueError, match="incomplete coordinate"):
        reader.read_screen()


def test_screen_reader_skips_low_confidence_and_out_of_bounds_boxes():
    data = fake_ocr_data()
    reader = LocalScreenReader(capture=FakeImage, ocr=lambda image: data)

    result = reader.read_screen()

    assert [block.text for block in result.blocks] == ["Download Only", "Cancel"]


def test_screen_reader_injected_backends_do_not_need_optional_packages():
    reader = LocalScreenReader(
        capture=FakeImage,
        ocr=lambda image: {
            "text": ["Settings"],
            "left": [10],
            "top": [10],
            "width": [50],
            "height": [15],
            "conf": ["99"],
        },
    )

    assert reader.read_screen().text == "Settings"
