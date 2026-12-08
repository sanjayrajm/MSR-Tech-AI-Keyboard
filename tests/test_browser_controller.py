import pytest

from msr_ai_keyboard.browser.controller import (
    BrowserAutomationController,
    BrowserAutomationError,
    BrowserRuntimeUnavailable,
    BrowserWorkflow,
    validate_http_url,
    validate_workflow,
)


@pytest.mark.parametrize("url", [
    "javascript:alert(1)", "file:///C:/secret.txt", "data:text/html,hello",
    "http://localhost:8000", "http://127.0.0.1:8000", "http://192.168.1.5",
    "https://user:password@example.com",
])
def test_rejects_unsafe_urls(url):
    with pytest.raises(ValueError):
        validate_http_url(url)


def test_accepts_public_http_and_https_urls():
    assert validate_http_url("https://example.com") == "https://example.com"
    assert validate_http_url("http://example.com/page") == "http://example.com/page"


def test_form_fields_must_be_paired_and_bounded():
    with pytest.raises(ValueError, match="supplied together"):
        validate_workflow("https://example.com", selector="#name")
    with pytest.raises(ValueError, match="cannot be empty"):
        validate_workflow("https://example.com", selector="#name", value=" ")
    with pytest.raises(ValueError, match="limited"):
        validate_workflow("https://example.com", selector="#name", value="x" * 2001)


def test_submit_requires_form_fill():
    with pytest.raises(ValueError, match="Fill a form field"):
        validate_workflow("https://example.com", submit_selector="button[type=submit]")


def test_workflow_normalizes_safe_inputs():
    workflow = validate_workflow(
        " https://example.com ", " #name ", "Sunil", " button[type=submit] "
    )
    assert workflow == BrowserWorkflow(
        "https://example.com", "#name", "Sunil", "button[type=submit]"
    )


def test_controller_reports_missing_playwright_runtime(monkeypatch):
    import builtins

    original_import = builtins.__import__

    def import_without_playwright(name, *args, **kwargs):
        if name.startswith("playwright"):
            raise ImportError("not installed")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_playwright)
    controller = BrowserAutomationController()
    with pytest.raises(BrowserRuntimeUnavailable):
        controller.run(BrowserWorkflow("https://example.com"))



def test_form_submission_requires_exact_explicit_approval():
    workflow = validate_workflow(
        "https://example.com", "#message", "Hello", "button[type=submit]"
    )
    controller = BrowserAutomationController()

    with pytest.raises(BrowserAutomationError, match="requires a separate approval"):
        controller.run(workflow)

    approval = controller.approve_submission(workflow)
    assert approval.workflow == workflow


def test_submission_approval_cannot_be_created_without_submit_selector():
    workflow = validate_workflow("https://example.com")
    with pytest.raises(ValueError, match="submit selector"):
        BrowserAutomationController.approve_submission(workflow)
