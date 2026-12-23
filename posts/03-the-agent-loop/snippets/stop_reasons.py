"""When may the loop stop? The field stop_reason, compared with "there was no tool call".

We build one response for each of seven stop_reason values of the Anthropic Messages API. Only the tool_use response
carries a tool call. Then two checks say whether the loop may take the response as its final answer. The naive one asks
only whether a tool call is missing. is_final() also asks for a stop_reason which means that the model really finished.
Look for the rows where the last two columns differ. Two newer values, server_timeout (beta) and
schema_enforcement_failed, are not in the table, and is_final() says "no" to them as well.
"""
from dataclasses import dataclass, field

TERMINAL = {"end_turn", "stop_sequence"}


def is_final(resp) -> bool:
    return resp.stop_reason in TERMINAL and not resp.tool_uses


def naive_is_final(resp) -> bool:
    return not resp.tool_uses


@dataclass
class Response:
    stop_reason: str
    tool_uses: list = field(default_factory=list)


STOP_REASONS = ["end_turn", "tool_use", "max_tokens", "stop_sequence", "refusal", "pause_turn",
                "model_context_window_exceeded"]

if __name__ == "__main__":
    print(f"{'stop_reason':31}{'tool call':>10}{'naive: answer?':>16}{'is_final():':>13}")
    wrong = []
    for reason in STOP_REASONS:
        resp = Response(reason, ["calculator"] if reason == "tool_use" else [])
        naive, right = naive_is_final(resp), is_final(resp)
        print(f"{reason:31}{'yes' if resp.tool_uses else 'no':>10}{'yes' if naive else 'no':>16}"
              f"{'yes' if right else 'no':>13}")
        if naive != right:
            wrong.append(reason)
    print(f"the naive check takes {len(wrong)} non-answers as answers: {', '.join(wrong)}")
