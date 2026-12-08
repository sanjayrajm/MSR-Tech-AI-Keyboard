"""Strict parsers for model-suggested actions; parsing never executes anything."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from msr_ai_keyboard.automation.desktop_controller import AutomationApproval, DesktopAutomationController
from msr_ai_keyboard.browser.controller import BrowserWorkflow, validate_workflow


_ACTION_BLOCK = re.compile(r"```msr-action\s*\n(.*?)\n```", re.DOTALL)


@dataclass(frozen=True, slots=True)
class ParsedTypingProposal:
    visible_text: str
    approval: AutomationApproval


@dataclass(frozen=True, slots=True)
class ParsedBrowserProposal:
    visible_text: str
    workflow: BrowserWorkflow


ParsedActionProposal = ParsedTypingProposal | ParsedBrowserProposal


class ActionProposalError(ValueError):
    """Raised when an assistant action proposal is malformed or unsupported."""


def parse_action_proposal(reply: str) -> ParsedActionProposal | None:
    """Extract one explicitly marked action and validate it without executing it."""
    matches = list(_ACTION_BLOCK.finditer(reply))
    if not matches:
        return None
    if len(matches) != 1:
        raise ActionProposalError("Only one action proposal can be reviewed at a time.")
    try:
        payload = json.loads(matches[0].group(1))
    except json.JSONDecodeError as exc:
        raise ActionProposalError("The proposed action is not valid JSON.") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("action"), str):
        raise ActionProposalError('A proposal must contain an "action" field.')
    action = payload["action"]
    try:
        if action == "type_text":
            if set(payload) != {"action", "text"} or not isinstance(payload["text"], str):
                raise ActionProposalError('type_text requires exactly a string "text" field.')
            result: AutomationApproval | BrowserWorkflow = DesktopAutomationController.approve_text(payload["text"])
        elif action == "open_url":
            if set(payload) != {"action", "url"} or not isinstance(payload["url"], str):
                raise ActionProposalError('open_url requires exactly a string "url" field.')
            result = validate_workflow(payload["url"])
        elif action == "fill_field":
            if set(payload) != {"action", "url", "selector", "value"}:
                raise ActionProposalError("fill_field requires exactly url, selector, and value fields.")
            if not all(isinstance(payload[key], str) for key in ("url", "selector", "value")):
                raise ActionProposalError("Browser proposal fields must all be strings.")
            result = validate_workflow(payload["url"], payload["selector"], payload["value"])
        else:
            raise ActionProposalError(f"Unsupported action: {action}.")
    except (TypeError, ValueError) as exc:
        if isinstance(exc, ActionProposalError):
            raise
        raise ActionProposalError(str(exc)) from exc

    visible = (reply[:matches[0].start()] + reply[matches[0].end():]).strip()
    if isinstance(result, BrowserWorkflow):
        return ParsedBrowserProposal(visible_text=visible, workflow=result)
    return ParsedTypingProposal(visible_text=visible, approval=result)
