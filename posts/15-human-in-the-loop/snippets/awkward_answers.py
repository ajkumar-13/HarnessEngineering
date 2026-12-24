"""Six awkward moments for an approval gate that answers later.

The decider is the one from async_approval.py, unchanged. Here we give it the situations that a demo leaves out:
nobody answers, the answer is late, two people answer, the call changes while it waits, the world changes while it
waits, and the program restarts. Look for the lines where something runs that nobody approved, and for the one
where the record is wrong as well. Everything is a toy: no build is deployed.
"""
import queue
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from async_approval import (ApprovalGate, ScriptedModel, Tool, ToolRegistry,  # noqa: E402
                            queued_decider, run, text_response, tool_response)

WAIT = 0.2                       # seconds until a request expires, in every case below


def ask(tool, args, reviewer):
    """Put one call to a fresh decider. `reviewer` gets the request and may answer it from another thread."""
    outbox, record = queue.Queue(), []
    decide = queued_decider(outbox, record, timeout=WAIT)
    thread = threading.Thread(target=lambda: reviewer(outbox.get()), daemon=True)
    thread.start()
    approved = decide(tool, args, "sensitive tool call")
    thread.join()                # let a late reviewer finish, so that the cases do not overlap
    return ("runs" if approved else "denied"), record[0]["who"]


def silent(request):
    """The notification went to a channel that nobody reads."""


def answers(*verdicts, after=0.0):
    """A reviewer, or several, who send these verdicts for the right request, one after the other."""
    def reviewer(request):
        time.sleep(after)
        for verdict in verdicts:
            request.reply.put(("reviewer", verdict, request.id))
    return reviewer


def deploy_while(change):
    """One approved deploy through the project's own loop, with `change` happening while the request waits."""
    world, seen, shipped, outbox = {"build": 41}, [], [], queue.Queue()
    call = tool_response("deploy", {"target": "staging"}, id="t1", tokens=10)
    deploy = Tool("deploy", "Deploy the current build.",
                  {"type": "object", "properties": {"target": {"type": "string"}}, "required": ["target"]},
                  lambda a: shipped.append(f"build {world['build']} to {a['target']}") or "deployed",
                  sensitive=True)

    def reviewer():
        request = outbox.get()
        seen.append(f"build {world['build']} to {request.args['target']}")
        change(call.tool_uses[0].input, world)                    # then something changes
        request.reply.put(("reviewer", True, request.id))         # and the yes arrives

    thread = threading.Thread(target=reviewer, daemon=True)
    thread.start()
    record = []
    gate = ApprovalGate(decide=queued_decider(outbox, record, timeout=WAIT))
    run(ScriptedModel([call, text_response("done", tokens=2)]), ToolRegistry([deploy]), "Ship it.", approval=gate)
    thread.join()
    return f"   the reviewer saw {seen[0]}; shipped: {shipped[0]}; the record says: {record[0]['args']['target']}"


def main():
    print("1. nobody answers")
    for tool in ("deploy", "send_invoice"):
        print(f"   {tool:<14}-> {' by '.join(ask(tool, {}, silent))}")
    print("2. a yes arrives after the timeout")
    print(f"   {'deploy':<14}-> {' by '.join(ask('deploy', {}, answers(True, after=WAIT + 0.1)))}")
    print("3. two people answer")
    for first, second in ((True, False), (False, True)):
        words = ["yes" if v else "no" for v in (first, second)]
        print(f"   {words[0] + ', then ' + words[1]:<14}-> {' by '.join(ask('deploy', {}, answers(first, second)))}")
    print("4. the call changes between the request and the yes")
    print(deploy_while(lambda args, world: args.update(target="production")))
    print("5. the call stays the same, and a new build arrives")
    print(deploy_while(lambda args, world: world.update(build=42)))

    print("6. the program restarts while request 1 waits")
    before = queue.Queue()
    queued_decider(before, [], timeout=0.01)("deploy", {"target": "staging"}, "sensitive tool call")
    after = queue.Queue()                                         # a new process begins with an empty queue
    print(f"   requests waiting after the restart: {after.qsize()}")
    queued_decider(after, [], timeout=0.01)("deploy", {"target": "production"}, "sensitive tool call")
    print(f"   number of the old request: {before.get().id}; of the first new one: {after.get().id}")


if __name__ == "__main__":
    main()
