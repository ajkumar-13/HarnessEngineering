"""One MCP tool call inside the act step: what the client sends, and what the loop gets back.

There is no real server here. StubClient prints the message that a real client would send, and returns a prepared
answer in the shape that the specification asks for. DownClient behaves like a server that cannot be reached.
Look at the last two lines of the output: a timeout and a malformed answer both come back as an ordinary result
with an "error" in it, which the model can read.
"""
import json

class StubClient:
    """Stands in for a real JSON-RPC client so this snippet runs on its own."""
    def __init__(self):
        self.next_id = 1

    def request(self, method: str, params: dict) -> dict:
        params = {**params, "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                                      "io.modelcontextprotocol/clientCapabilities": {}}}  # sent with every request, because no session remembers it
        frame = {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params}
        self.next_id += 1
        print("client sends:  ", json.dumps(frame))
        return {"resultType": "complete", "content": [{"type": "text", "text": "TICKET-4417 created"}],
                "isError": False}

class DownClient(StubClient):
    """A server that never answers."""
    def request(self, method: str, params: dict) -> dict:
        raise TimeoutError("no response in 30 s")

def validate(result: dict) -> dict:
    """Check the form of a result. This says nothing about what the text in it wants."""
    if not isinstance(result, dict) or not isinstance(result.get("content"), list):
        return {"error": "malformed tool result"}
    if result.get("isError"):
        return {"error": "tool reported an error", "content": result["content"]}
    return result

def call_mcp_tool(client, name: str, arguments: dict) -> dict:
    try:
        result = client.request("tools/call", {"name": name, "arguments": arguments})
    except (TimeoutError, ConnectionError) as exc:
        return {"error": f"{name} unavailable: {exc}"}   # the model reads this, and the run goes on
    return validate(result)   # check the form before the model reads it


if __name__ == "__main__":
    args = {"title": "Disk full on web-03"}
    print("observation:   ", json.dumps(call_mcp_tool(StubClient(), "create_ticket", args)))
    print("server down:   ", json.dumps(call_mcp_tool(DownClient(), "create_ticket", args)))
    print("bad result:    ", json.dumps(validate({"text": "TICKET-4417 created"})))
