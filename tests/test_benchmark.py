from pathlib import Path

import pytest

from msr_ai_keyboard.runtime.benchmark import BenchmarkError, benchmark_model


class FakeModel:
    def create_chat_completion(self, **kwargs):
        assert kwargs["temperature"] == 0.0
        assert kwargs["messages"][0]["role"] == "user"
        return {
            "usage": {"prompt_tokens": 12, "completion_tokens": 20},
            "choices": [{"message": {"content": "A short benchmark response."}}],
        }


def test_benchmark_model_reports_configuration_and_metrics(tmp_path):
    model_file = tmp_path / "test.gguf"
    model_file.write_bytes(b"gguf fixture")

    result = benchmark_model(
        model_file,
        context_size=1024,
        threads=4,
        gpu_layers=0,
        prompt="தமிழில் அல்காரிதம் என்றால் என்ன?",
        model_factory=lambda **kwargs: FakeModel(),
    )

    assert result["model_file"] == "test.gguf"
    assert result["context_size"] == 1024
    assert result["threads_requested"] == 4
    assert result["gpu_layers"] == 0
    assert result["completion_tokens"] == 20
    assert result["tokens_per_second"] > 0
    assert result["mode"] == "CPU"


@pytest.mark.parametrize(
    "options",
    [
        {"context_size": 100},
        {"threads": -1},
        {"gpu_layers": -1},
        {"max_tokens": 0},
    ],
)
def test_benchmark_rejects_invalid_options(tmp_path, options):
    model_file = tmp_path / "test.gguf"
    model_file.write_bytes(b"gguf fixture")
    with pytest.raises(BenchmarkError):
        benchmark_model(
            model_file, model_factory=lambda **kwargs: FakeModel(), **options
        )


def test_benchmark_rejects_missing_model(tmp_path):
    with pytest.raises(BenchmarkError, match="existing .gguf"):
        benchmark_model(tmp_path / "missing.gguf")
