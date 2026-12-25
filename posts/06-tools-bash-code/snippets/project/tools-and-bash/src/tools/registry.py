"""Tool + ToolRegistry: validate the model's tool call, then dispatch it.

`dispatch` checks the input against the tool's schema, runs the tool only if the
input passes, and turns an exception into text. Whatever the tool does, the loop
gets a string that the model can read.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from typing import Callable, Iterable

from .schema import validate


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    run: Callable[[dict], str]


class ToolRegistry:
    def __init__(self, tools: Iterable[Tool] = ()):
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            self.add(tool)

    def add(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"two tools are called '{tool.name}'")
        self._tools[tool.name] = tool

    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[dict]:
        """The tool definitions as the provider wants them, sent with every call."""
        # A copy: a caller who changes it must not change what dispatch() checks.
        return [{"name": t.name, "description": t.description,
                 "input_schema": copy.deepcopy(t.input_schema)} for t in self._tools.values()]

    def dispatch(self, name: str, tool_input: dict) -> str:
        """Validate, then execute. The answer is always text, never an exception."""
        tool = self._tools.get(name)
        if tool is None:
            return f"error: unknown tool '{name}'"
        try:
            problems = validate(tool_input, tool.input_schema)
            if problems:
                return "error: invalid input: " + "; ".join(problems)
            result = tool.run(tool_input)
            if result is None or result == "":
                return "(no output)"
            return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
        except (Exception, SystemExit) as e:  # a tool must not end the loop
            return f"error: {type(e).__name__}: {e}"
