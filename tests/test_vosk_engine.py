import json

import pytest

from msr_ai_keyboard.speech.vosk_engine import (
    transcript_from_result,
    validate_speech_model,
)


def test_validate_speech_model_accepts_vosk_folder(tmp_path):
    (tmp_path / "am").mkdir()
    (tmp_path / "conf").mkdir()

    assert validate_speech_model(tmp_path) == tmp_path.resolve()


def test_validate_speech_model_rejects_non_model_folder(tmp_path):
    with pytest.raises(ValueError, match="top-level folder"):
        validate_speech_model(tmp_path)


def test_transcript_from_result_extracts_text():
    assert transcript_from_result(json.dumps({"text": "hello from MSR"})) == "hello from MSR"


def test_transcript_from_result_handles_empty_and_invalid_payloads():
    assert transcript_from_result('{"text": ""}') == ""
    assert transcript_from_result("not json") == ""
    assert transcript_from_result('{"text": 42}') == ""
