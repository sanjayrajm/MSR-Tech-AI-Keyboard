import pytest

from msr_ai_keyboard.assistant.action_proposals import (
    ActionProposalError,
    parse_action_proposal,
)


def test_parse_type_text_proposal_without_executing_it():
    reply = 'I can type this for you.\n\n```msr-action\n{"action":"type_text","text":"Hello Sunil"}\n```'
    proposal = parse_action_proposal(reply)

    assert proposal is not None
    assert proposal.visible_text == "I can type this for you."
    assert proposal.approval.action == "type_text"
    assert proposal.approval.payload == "Hello Sunil"


def test_plain_reply_has_no_action_proposal():
    assert parse_action_proposal("Here is the explanation.") is None


@pytest.mark.parametrize("payload", [
    '{"action":"run_shell","text":"whoami"}',
    '{"action":"type_text","text":"வணக்கம்"}',
    '{"action":"type_text","text":""}',
    '{"action":"type_text","text":"x","extra":true}',
    '{"action":"type_text","text":42}',
    'not json',
])
def test_reject_unsupported_or_invalid_proposals(payload):
    with pytest.raises(ActionProposalError):
        parse_action_proposal(f"```msr-action\n{payload}\n```")


def test_reject_multiple_action_blocks():
    block = '```msr-action\n{"action":"type_text","text":"one"}\n```'
    with pytest.raises(ActionProposalError, match="Only one"):
        parse_action_proposal(block + "\n" + block)
