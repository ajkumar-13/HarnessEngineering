"""A couple of tiny tools for the loop.

The calculator walks the syntax tree of the expression instead of calling
`eval`, because a tool is a place where things get executed. It accepts numbers
and basic arithmetic, and it refuses powers so large that the sum would never
end: the loop's exits are checked between tool calls and cannot stop a tool.
Sandboxing tools in general is a subject of its own.
"""
from __future__ import annotations

import ast
import operator
from dataclasses import dataclass, field
from typing import Callable

MAX_BITS = 10_000   # the largest power of whole numbers, about 3,000 digits


def _power(base, exponent):
    whole = isinstance(base, int) and isinstance(exponent, int)
    if whole and abs(base) > 1 and base.bit_length() * exponent > MAX_BITS:
        raise ValueError("power too large")
    return base ** exponent


_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: _power,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


@dataclass
class Tool:
    name: str
    description: str
    run: Callable[[dict], str]   # returns text, which goes into the tool_result as it is
    input_schema: dict = field(default_factory=lambda: {
        "type": "object", "properties": {}, "additionalProperties": True})


def _eval(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):   # not True
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported expression")


def _calculator(args: dict) -> str:
    try:
        expr = str(args.get("expression", "")).strip()
        return str(_eval(ast.parse(expr, mode="eval").body))
    except Exception as e:  # a tool returns errors as observations, it never raises
        return f"error: {e}"


def _echo(args: dict) -> str:
    return str(args.get("text", ""))


calculator = Tool(
    "calculator", "Evaluate a basic arithmetic expression.", _calculator,
    {"type": "object",
     "properties": {"expression": {"type": "string"}},
     "required": ["expression"]},
)

echo = Tool(
    "echo", "Return the given text unchanged.", _echo,
    {"type": "object",
     "properties": {"text": {"type": "string"}},
     "required": ["text"]},
)

DEFAULT_TOOLS = [calculator, echo]
