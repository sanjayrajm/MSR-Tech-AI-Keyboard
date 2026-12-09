"""Restricted Playwright browser workflow with explicit user consent."""
from dataclasses import dataclass
from ipaddress import ip_address
import os
import socket
from pathlib import Path
import sys
from urllib.parse import urlparse


MAX_PAGE_TEXT = 12000
MAX_FORM_VALUE = 2000


class BrowserAutomationError(RuntimeError):
    """Raised when a browser workflow cannot be completed safely."""


class BrowserRuntimeUnavailable(BrowserAutomationError):
    """Raised when Playwright or its browser runtime is unavailable."""


@dataclass(frozen=True, slots=True)
class BrowserWorkflow:
    url: str
    selector: str | None = None
    value: str | None = None
    submit_selector: str | None = None


@dataclass(frozen=True, slots=True)
class BrowserSubmissionApproval:
    """One-use confirmation binding a submission to its exact URL and form payload."""

    workflow: BrowserWorkflow


def validate_http_url(url: str) -> str:
    candidate = url.strip()
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Enter a complete http:// or https:// website address.")
    if parsed.username or parsed.password:
        raise ValueError("Do not put usernames or passwords inside the website URL.")
    try:
        address = ip_address(parsed.hostname)
    except ValueError:
        address = None
    if address is not None and (address.is_private or address.is_loopback or address.is_link_local):
        raise ValueError("Private and local IP addresses are not supported by this browser workflow.")
    if parsed.hostname.lower() in {"localhost", "localhost.localdomain"}:
        raise ValueError("Localhost is not supported by this browser workflow.")
    return candidate


def validate_public_destination(url: str, resolver=None) -> str:
    """Reject hostnames with non-public DNS answers; recheck each browser request.

    This is defense in depth, not DNS pinning: the browser performs its own
    connection lookup after validation, leaving a narrow rebinding race.
    """
    candidate = validate_http_url(url)
    parsed = urlparse(candidate)
    hostname = parsed.hostname or ""
    try:
        literal = ip_address(hostname)
    except ValueError:
        literal = None

    if literal is not None:
        if not literal.is_global:
            raise ValueError("The destination IP address is not globally routable.")
        return candidate

    try:
        ascii_host = hostname.encode("idna").decode("ascii")
        lookup = resolver or socket.getaddrinfo
        answers = lookup(
            ascii_host,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError("The website hostname could not be safely resolved.") from exc

    addresses = {item[4][0].split("%", 1)[0] for item in answers if item and item[4]}
    if not addresses:
        raise ValueError("The website hostname did not resolve to an IP address.")
    for raw_address in addresses:
        try:
            address = ip_address(raw_address)
        except ValueError as exc:
            raise ValueError("The website hostname returned an invalid IP address.") from exc
        if not address.is_global or address.is_multicast:
            raise ValueError(
                "The website hostname resolves to a private, local, or reserved address."
            )
    return candidate


def validate_workflow(
    url: str,
    selector: str | None = None,
    value: str | None = None,
    submit_selector: str | None = None,
) -> BrowserWorkflow:
    safe_url = validate_http_url(url)
    if (selector is None) != (value is None):
        raise ValueError("A form selector and its text value must be supplied together.")
    if selector is not None:
        if not selector.strip() or len(selector) > 500:
            raise ValueError("The CSS selector must contain 1 to 500 characters.")
        if not value or not value.strip():
            raise ValueError("The form value cannot be empty.")
        if len(value) > MAX_FORM_VALUE:
            raise ValueError(f"Form values are limited to {MAX_FORM_VALUE} characters.")
    if submit_selector is not None:
        if selector is None:
            raise ValueError("Fill a form field before requesting a submit action.")
        if not submit_selector.strip() or len(submit_selector) > 500:
            raise ValueError("The submit selector must contain 1 to 500 characters.")
    return BrowserWorkflow(
        url=safe_url,
        selector=selector.strip() if selector else None,
        value=value,
        submit_selector=submit_selector.strip() if submit_selector else None,
    )


class BrowserAutomationController:
    """Run one visible browser workflow, then close its isolated browser context."""

    def __init__(self, playwright_factory=None, resolver=None) -> None:
        self._playwright_factory = playwright_factory
        self._resolver = resolver

    @staticmethod
    def approve_submission(workflow: BrowserWorkflow) -> BrowserSubmissionApproval:
        if workflow.submit_selector is None:
            raise ValueError("A submit selector is required before approving submission.")
        validated = validate_workflow(
            workflow.url, workflow.selector, workflow.value, workflow.submit_selector
        )
        return BrowserSubmissionApproval(validated)

    def run(
        self,
        workflow: BrowserWorkflow,
        submission_approval: BrowserSubmissionApproval | None = None,
    ) -> str:
        validated = validate_workflow(
            workflow.url, workflow.selector, workflow.value, workflow.submit_selector
        )
        if validated.submit_selector is not None:
            if submission_approval != BrowserSubmissionApproval(validated):
                raise BrowserAutomationError(
                    "Form submission requires a separate approval for this exact URL, selector, and value."
                )
        elif submission_approval is not None:
            raise BrowserAutomationError("A submission approval was supplied for a non-submit workflow.")
        validate_public_destination(validated.url, self._resolver)
        try:
            if self._playwright_factory is None:
                if getattr(sys, "frozen", False):
                    bundled_browsers = Path(sys._MEIPASS) / "ms-playwright"
                    if bundled_browsers.is_dir():
                        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(bundled_browsers)
                from playwright.sync_api import sync_playwright
                factory = sync_playwright
            else:
                factory = self._playwright_factory
        except ImportError as exc:
            raise BrowserRuntimeUnavailable(
                'Browser automation is optional. Install it with '
                'python -m pip install -e ".[browser]" and then run '
                'python -m playwright install chromium.'
            ) from exc

        try:
            with factory() as playwright:
                browser = playwright.chromium.launch(headless=False)
                context = browser.new_context(
                    accept_downloads=False,
                    ignore_https_errors=False,
                    service_workers="block",
                )
                def guard_request(route):
                    try:
                        validate_public_destination(route.request.url, self._resolver)
                    except ValueError:
                        route.abort()
                    else:
                        route.continue_()

                context.route("**/*", guard_request)
                page = context.new_page()
                page.set_default_timeout(10000)
                page.goto(validated.url, wait_until="domcontentloaded", timeout=30000)

                if validated.selector is not None:
                    field = page.locator(validated.selector).first
                    field.wait_for(state="visible")
                    field_type = field.get_attribute("type") or ""
                    tag_name = field.evaluate("(element) => element.tagName.toLowerCase()")
                    if tag_name not in {"input", "textarea"}:
                        raise BrowserAutomationError(
                            "Only visible text input and textarea fields can be filled."
                        )
                    if field_type.lower() in {
                        "password", "hidden", "file", "submit", "button", "checkbox",
                        "radio", "image", "reset",
                    }:
                        raise BrowserAutomationError(
                            "Password, hidden, file, and action controls cannot be filled."
                        )
                    field.fill(validated.value)

                if validated.submit_selector is not None:
                    submit = page.locator(validated.submit_selector).first
                    submit.wait_for(state="visible")
                    if not submit.is_enabled():
                        raise BrowserAutomationError("The selected submit control is disabled.")
                    # Submission is only reachable through a separately confirmed UI workflow.
                    submit.click()

                # Keep the visible window open briefly so the user can see the page and action.
                page.wait_for_timeout(8000)
                page_text = page.locator("body").inner_text(timeout=10000)
                title = page.title()
                result = f"Website: {page.url}\nTitle: {title}\n\n{page_text}"
                return result[:MAX_PAGE_TEXT]
        except BrowserAutomationError:
            raise
        except Exception as exc:
            message = str(exc)
            if "Executable doesn't exist" in message or "playwright install" in message.lower():
                raise BrowserRuntimeUnavailable(
                    "Chromium is not installed. Run: python -m playwright install chromium"
                ) from exc
            raise BrowserAutomationError(f"Browser workflow failed: {message}") from exc
