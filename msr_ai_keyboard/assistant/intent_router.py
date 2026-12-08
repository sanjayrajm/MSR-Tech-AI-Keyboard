"""Deterministic, local-only routing for a small set of safe assistant skills.

This router deliberately does not execute shell commands, Python, URLs, or arbitrary
model-generated tool calls. Unknown messages are passed to the configured AI provider.
"""
from __future__ import annotations

import ast
import operator
import re
from datetime import datetime


class UnsafeExpression(ValueError):
    """Raised when a calculator expression is outside the supported grammar."""


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MAX_ABS_VALUE = 10**15


def _evaluate_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        if abs(node.value) > _MAX_ABS_VALUE:
            raise UnsafeExpression("Numbers must be between -10^15 and 10^15.")
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 12 or abs(left) > 10**6):
            raise UnsafeExpression("Exponentiation is limited to small values.")
        try:
            result = _BINARY_OPERATORS[type(node.op)](left, right)
        except (ArithmeticError, OverflowError) as exc:
            raise UnsafeExpression("That calculation is undefined.") from exc
        if isinstance(result, complex) or abs(result) > _MAX_ABS_VALUE:
            raise UnsafeExpression("The result is outside the supported range.")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand))
    raise UnsafeExpression("Use numbers and +, -, *, /, //, %, parentheses, or small powers only.")


def calculate(expression: str) -> str:
    """Evaluate a bounded arithmetic expression without eval or code execution."""
    cleaned = expression.strip()
    if not cleaned or len(cleaned) > 160:
        raise UnsafeExpression("Enter a calculation of up to 160 characters.")
    if not re.fullmatch(r"[0-9+*/().%\-\s]+", cleaned):
        raise UnsafeExpression("Only basic arithmetic characters are allowed.")
    try:
        parsed = ast.parse(cleaned, mode="eval")
        result = _evaluate_node(parsed)
    except (SyntaxError, RecursionError) as exc:
        raise UnsafeExpression("That calculation could not be parsed.") from exc
    if isinstance(result, float):
        rendered = f"{result:.10g}"
    else:
        rendered = str(result)
    return rendered


def route_local_command(message: str, *, now: datetime | None = None) -> str | None:
    """Return a local skill response, or None when the AI provider should handle it."""
    cleaned = message.strip()
    normalized = re.sub(r"\s+", " ", cleaned.casefold()).strip(" .!?")
    if normalized in {"help", "commands", "/help", "what can you do"}:
        return (
            "Local commands available:\n"
            "• calculate 12 * (5 + 3) — safe basic arithmetic\n"
            "• what time is it? — this computer's local time\n"
            "• what's the date? — this computer's local date\n"
            "Other questions are sent to your selected local AI model."
        )
    if normalized in {"what time is it", "time", "current time", "tell me the time"}:
        current = now or datetime.now().astimezone()
        return f"This computer's local time is {current.strftime('%I:%M %p %Z')}."
    if normalized in {"what is the date", "what's the date", "today's date", "today date", "date"}:
        current = now or datetime.now().astimezone()
        return f"Today's date on this computer is {current.strftime('%A, %B %d, %Y')}."

    match = re.match(r"^(?:calculate|calc|kanakku)\s+(.+)$", cleaned, flags=re.IGNORECASE)
    if match:
        try:
            return f"Result: {calculate(match.group(1))}"
        except UnsafeExpression as exc:
            return f"I couldn't calculate that: {exc}"
    return None
