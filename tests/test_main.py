import pytest

from msr_ai_keyboard.main import main


def test_packaging_smoke_test_cli_returns_diagnostics_exit_code(monkeypatch, capsys):
    monkeypatch.setattr(
        "msr_ai_keyboard.diagnostics.run_packaging_smoke_test",
        lambda require_optional=False: (0, {"ok": True, "strict": require_optional}),
    )

    assert main(["--packaging-smoke-test", "--require-optional"]) == 0
    assert '"strict": true' in capsys.readouterr().out


def test_require_optional_needs_smoke_test_flag():
    with pytest.raises(SystemExit) as error:
        main(["--require-optional"])
    assert error.value.code == 2



def test_packaging_smoke_test_writes_report_file(monkeypatch, tmp_path):
    report_path = tmp_path / "diagnostics.json"
    monkeypatch.setenv("MSR_PACKAGING_REPORT", str(report_path))
    monkeypatch.setattr(
        "msr_ai_keyboard.diagnostics.run_packaging_smoke_test",
        lambda require_optional=False: (0, {"ok": True}),
    )

    assert main(["--packaging-smoke-test"]) == 0
    assert '"ok": true' in report_path.read_text(encoding="utf-8")
