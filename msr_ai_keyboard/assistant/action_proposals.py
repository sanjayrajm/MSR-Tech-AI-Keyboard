"""Strict parser for model-suggested actions; parsing never executes anything."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from msr_ai_keyboard.automation.desktop_controller import DesktopAutomationController, AutomationApproval


_ACTION_BLOCK = re.compile(r"```msr-action\s*\n(.*?)\n```", re.DOTALL)


@dataclass(frozen=True, slots=True)
class ParsedActionProposal:
    visible_text: str
    approval: AutomationApproval


class ActionProposalError(ValueError):
    """Raised when an assistant action proposal is malformed or unsupported."""


def parse_action_proposal(reply: str) -> ParsedActionProposal | None:
    """Extract at most one explicitly marked, narrowly supported action proposal."""
    matches = list(_ACTION_BLOCK.finditer(reply))
    if not matches:
        return None
    if len(matches) != 1:
        raise ActionProposalError("Only one action proposal can be reviewed at a time.")
    try:
        payload = json.loads(matches[0].group(1))
    except json.JSONDecodeError as exc:
        raise ActionProposalError("The proposed action is not valid JSON.") from exc
    if not isinstance(payload, dict) or set(payload) != {"action", "text"}:
        raise ActionProposalError('A proposal must contain exactly "action" and "text".')
    if payload["action"] != "type_text" or not isinstance(payload["text"], str):
        raise ActionProposalError("Only the type_text action is supported in this phase.")
    try:
        approval = DesktopAutomationController.approve_text(payload["text"])
    except (TypeError, ValueError) as exc:
        raise ActionProposalError(str(exc)) from exc
    visible = (reply[:matches[0].start()] + reply[matches[0].end():]).strip()
    return ParsedActionProposal(visible_text=visible, approval=approval)
