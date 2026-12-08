import pytest
from datetime import datetime, timezone

from msr_ai_keyboard.assistant.intent_router import UnsafeExpression, calculate, route_local_command

@pytest.mark.parametrize(("expression", "expected"), [
    ("2 + 3 * 4", "14"),
    ("(12 - 2) / 5", "2"),
    ("2 ** 8", "256"),
    ("-7 % 3", "-1"),
])
def test_calculate_basic_arithmetic(expression, expected):
    assert calculate(expression) == expected

@pytest.mark.parametrize("expression", [
    "__import__('os').system('whoami')",
    "open('secret.txt')",
    "2 ** 100",
    "1 / 0",
    "9" * 200,
    "1 + True",
])
def test_calculate_rejects_unsafe_or_invalid_expressions(expression):
    with pytest.raises(UnsafeExpression):
        calculate(expression)

def test_route_calculate_command():
    assert route_local_command("calculate 12 * (5 + 3)") == "Result: 96"
    assert route_local_command("kanakku 10 / 2") == "Result: 5"

def test_route_local_time_uses_supplied_local_datetime():
    local = datetime(2026, 12, 8, 21, 5, tzinfo=timezone.utc)
    assert route_local_command("what time is it?", now=local) == "This computer's local time is 09:05 PM UTC."

def test_route_local_date_uses_supplied_datetime():
    local = datetime(2026, 12, 8, tzinfo=timezone.utc)
    assert route_local_command("what's the date?", now=local) == "Today's date on this computer is Tuesday, December 08, 2026."

def test_unknown_message_is_left_for_local_ai():
    assert route_local_command("Explain Dijkstra's algorithm") is None
