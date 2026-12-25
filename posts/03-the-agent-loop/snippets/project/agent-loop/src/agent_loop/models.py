"""Models the loop can drive.

The message format is **Anthropic-native** on purpose: the loop's `messages`
list is exactly what you would send to the Messages API, so the real adapter is
a thin pass-through. `ScriptedModel` fakes responses so the whole test suite and
the demo run offline, with no API key.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, Sequence, runtime_checkable


@dataclass
class ToolUse:
    """One tool call the model asked for."""
    id: str
    name: str
    input: dict


@dataclass
class ModelResponse:
    """One turn's output, normalised across providers.

    `content_blocks` is what to append to the transcript as the assistant
    message (Anthropic content-block shape). `tool_uses` is the same tool calls
    parsed out for convenience. `is_final()` is true when the model asked for no
    tools, which this loop takes for exit (1), a final answer.
    """
    content_blocks: list[dict]
    tool_uses: list[ToolUse] = field(default_factory=list)
    text: str = ""
    tokens: int = 0

    def is_final(self) -> bool:
        return not self.tool_uses


@runtime_checkable
class Model(Protocol):
    def respond(self, system: str | None, messages: list[dict],
                tools: Sequence) -> ModelResponse: ...


# ---- helpers to build scripted responses (used by tests and the demo) -------

def text_response(text: str, *, tokens: int = 1) -> ModelResponse:
    return ModelResponse([{"type": "text", "text": text}], [], text, tokens)


def tool_response(name: str, tool_input: dict, *, id: str = "tu_1",
                  text: str = "", tokens: int = 1) -> ModelResponse:
    blocks: list[dict] = []
    if text:
        blocks.append({"type": "text", "text": text})
    blocks.append({"type": "tool_use", "id": id, "name": name, "input": tool_input})
    return ModelResponse(blocks, [ToolUse(id, name, tool_input)], text, tokens)


@dataclass
class ScriptedModel:
    """A deterministic model for tests and demos: replays a fixed list of
    responses in order. It ignores `messages`, because the point is that every run
    is the same. When the script is used up it returns a final answer, so that no
    loop can hang."""
    script: list[ModelResponse]
    _i: int = 0

    def respond(self, system, messages, tools) -> ModelResponse:
        if self._i >= len(self.script):
            return text_response("(script exhausted)", tokens=1)
        resp = self.script[self._i]
        self._i += 1
        return resp


# The stop reasons of a complete response. Any other value means cut off, refused or paused.
COMPLETE = {"end_turn", "stop_sequence", "tool_use"}


@dataclass
class AnthropicModel:
    """Real adapter over the Anthropic Messages API.

    It needs the `anthropic` package and an API key. The offline tests put a fake
    client in its place. The message format the loop maintains is already
    Anthropic-native, so this simply forwards it.

    An incomplete response raises an error, which ends the run. A production loop
    would act on each `stop_reason` instead, for example continue a paused turn.
    """
    model: str = "claude-sonnet-5-6"
    max_tokens: int = 16_000   # thinking counts towards it, so leave room for the answer
    _client: object = None

    def respond(self, system, messages, tools) -> ModelResponse:
        if self._client is None:
            import anthropic  # optional dependency
            self._client = anthropic.Anthropic()
        api_tools = [{"name": t.name, "description": t.description,
                      "input_schema": t.input_schema} for t in tools]
        kwargs: dict = {"model": self.model, "max_tokens": self.max_tokens,
                        "messages": messages}
        if system:
            kwargs["system"] = system
        if api_tools:
            kwargs["tools"] = api_tools
        resp = self._client.messages.create(**kwargs)
        # The loop takes "no tool call" for an answer, and half a sentence has no tool call either.
        if resp.stop_reason not in COMPLETE:
            raise RuntimeError(f"incomplete response: stop_reason is {resp.stop_reason!r}")
        blocks = [b.model_dump() for b in resp.content]
        tool_uses = [ToolUse(b["id"], b["name"], b["input"])
                     for b in blocks if b.get("type") == "tool_use"]
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        usage = getattr(resp, "usage", None)
        # With prompt caching on, input_tokens leaves out the cached tokens. Add those fields too,
        # or the budget counts too little.
        tokens = (usage.input_tokens + usage.output_tokens) if usage else 0
        return ModelResponse(blocks, tool_uses, text, tokens)
