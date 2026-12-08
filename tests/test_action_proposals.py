import pytest

from msr_ai_keyboard.assistant.action_proposals import (
    ActionProposalError,
    ParsedBrowserProposal,
    ParsedTypingProposal,
    parse_action_proposal,
)


def _block(payload: str) -> str:
    return f"```msr-action\n{payload}\n```"


def test_parse_type_text_proposal_without_executing_it():
    reply = 'I can type this for you.\n\n' + _block('{"action":"type_text","text":"Hello Sunil"}')
    proposal = parse_action_proposal(reply)

    assert isinstance(proposal, ParsedTypingProposal)
    assert proposal.visible_text == "I can type this for you."
    assert proposal.approval.action == "type_text"
    assert proposal.approval.payload == "Hello Sunil"


def test_parse_open_url_browser_proposal():
    proposal = parse_action_proposal(
        "I can inspect this site.\n" + _block('{"action":"open_url","url":"https://example.com"}')
    )
    assert isinstance(proposal, ParsedBrowserProposal)
    assert proposal.workflow.url == "https://example.com"
    assert proposal.workflow.selector is None


def test_parse_fill_field_browser_proposal_without_submission():
    proposal = parse_action_proposal(_block(
        '{"action":"fill_field","url":"https://example.com/contact",'
        '"selector":"#message","value":"Hello"}'
    ))
    assert isinstance(proposal, ParsedBrowserProposal)
    assert proposal.workflow.selector == "#message"
    assert proposal.workflow.value == "Hello"
    assert proposal.workflow.submit_selector is None


def test_plain_reply_has_no_action_proposal():
    assert parse_action_proposal("Here is the explanation.") is None


@pytest.mark.parametrize("payload", [
    '{"action":"run_shell","text":"whoami"}',
    '{"action":"type_text","text":"வணக்கம்"}',
    '{"action":"type_text","text":""}',
    '{"action":"type_text","text":"x","extra":true}',
    '{"action":"type_text","text":42}',
    '{"action":"submit_form","url":"https://example.com"}',
    '{"action":"open_url","url":"http://127.0.0.1"}',
    '{"action":"open_url","url":"javascript:alert(1)"}',
    '{"action":"fill_field","url":"https://example.com","selector":"#password","value":"secret"}',
    '{"action":"fill_field","url":"https://example.com","selector":"#message"}',
    'not json',
])
def test_reject_unsupported_or_invalid_proposals(payload):
    with pytest.raises(ActionProposalError):
        parse_action_proposal(_block(payload))


def test_reject_multiple_action_blocks():
    block = _block('{"action":"type_text","text":"one"}')
    with pytest.raises(ActionProposalError, match="Only one"):
        parse_action_proposal(block + "\n" + block)
