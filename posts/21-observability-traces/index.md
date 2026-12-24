# 21 - Observability and trace-driven repair: seeing what the harness did

> **TL;DR.** An agent has worked through forty steps, the result is wrong, and the agent's own account will not tell you which step it was. In this post the harness keeps a record of its own, a **trace**, and we learn to read it, to find the part that needs repair, and to try the repair on the old run. We also look at what such a record misses, and at who should not be reading it.

![A waterfall of nineteen spans for one run on a time axis of about 18 simulated seconds: the root agent.run with stop.reason completed, six iterations each opening with a blue model call whose input tokens climb from 6,000 to 21,500, five orange tool spans tagged ok, blocked, refused, ok and denied, the 7.8-second run_tests span edged in red as the outlier, and a purple verify.gate that passes at the end.](diagrams/01-trace-tree.svg)

*One run as a trace. Each bar is a **span**, one timed step. The top bar says why the run ended, and each tool call says which layer decided about it.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Two fields carry most of the diagnosis:** why the run stopped, and which layer decided about each tool call. Nothing breaks if you forget them.
- **A killed process leaves no last word.** Spans are written when they end, so the top span of such a run never arrives.
- **Read the shape first, then the numbers.** A long tail of equal steps, a missing check and a sudden jump in tokens show before you read any text.
- **A child process joins the tree only if you hand it the parent's id,** and at the right moment.
- **A replay of an old run works until the new harness asks for something else.** Look results up by call, judge the outcome, and never let a replay touch real systems.
- **Finding the exact faulty step is hard.** In one study the best method that only read the traces found it in 30% of 220 failed runs. Experts do not always agree either.
- **A trace is a copy of private data.** Keep the skeleton, be sparing with the texts, and decide who may read them.

**Have ten minutes?** Read [Section 3](#3-the-stop-reason-and-the-gate-outcomes) for the two fields, [Section 7](#7-replays-and-regression-detection) for replays, and [Section 8](#8-sampling-retention-and-who-can-read-a-trace) for privacy.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the agent loop and its four exits.
>
> **Safe to skip?** You can skip this post if every run of yours already records why it stopped, even when it raised, if your traces tell a hook's block from a sandbox's refusal, and if you can replay a recorded run against a harness that no longer makes the same calls.
>
> **After reading, you will be able to:**
>
> - Instrument a loop so every run emits nested spans with a stop reason on the root and the deciding gate's outcome on every tool span.
> - Read the geometry of a trace tree and localise a failure to the harness component that owns its fix.
> - Carry a span context across a process boundary with a W3C traceparent, and use a span link for work that outlives its parent.
> - Replay a recorded run against a changed harness, choose what happens at the first divergence, and grow a regression set from real failures.
> - Set sampling, retention and access for traces, and keep an agent that reads traces to proposing fixes rather than applying them.

---

## 1. The question: which component failed, on which step, and why?

You have landed in Lisbon. Your suitcase has landed in Oslo. "It's lost," says a passenger beside you, which is a feeling and not a finding. The person at the counter types in the number on your tag and reads aloud: checked in at 06:10, sorted onto belt 7 at 06:42, loaded at 07:05, unloaded in Oslo at 09:50.

So nothing was lost. Everybody after 06:42 did their job perfectly, on the wrong suitcase. The mistake has a place and a time, and tomorrow somebody can look at the scanner above belt 7.

"The agent is flaky" is the passenger's sentence. A run may contain forty model calls, a dozen commands and a sub-agent, and at the end you see one answer. Victory declaration, doom loop and the other failure modes of [post 05](hrn-005) look much alike from there. "The loop repeated one call twelve times, and nothing stopped it" is the sentence from the counter. It names a component, so you can repair it and keep it repaired ([post 10](hrn-010)).

Two things make agents harder to follow than an ordinary web service. Their runs are long and nested, so a fault in step 14 lies under thirteen steps that look fine. And without a record from outside, all you have is the transcript, in which the agent itself says how it went. Never ask the suitcase. **A trace is written by the harness at each stop, and not by the agent.**

This is component 11 on the map of [post 02](hrn-002), and it makes the other ten visible. [Observability](ctx-022) in *Context Engineering* covers a single call of an application, with its dashboard, costs and privacy. Here we follow a whole autonomous run.

---

## 2. What to log: the span

A trace consists of **spans**. A span is one timed operation: a name, a start, an end, a status, a **parent**, and a set of named values called attributes. Because each span names its parent, the spans of a run form a tree. The one at the top, without a parent, is the **root**.

This vocabulary is older than agents. It comes from OpenTelemetry (OTel), the vendor-neutral standard for tracing. Our tracer, in [`trace_loop.py`](codebox), opens a span at each level of the loop, and Section 6 adds the sub-agent's:

| Span | Opened | What it records | The question it answers |
|---|---|---|---|
| `agent.run` | once per run | task, `harness.version`, total input tokens, `stop.reason` | why did this run end? |
| `iteration` | once per turn | `iteration.index` | what happened in step *n*? |
| `model.call` | around each call to the model | `gen_ai.usage.input_tokens`, duration | where did the window grow? |
| `tool.<name>` | around each tool call | the tool's name, redacted arguments, `outcome`, the *path* of a large output | which layer decided? |
| `subagent.run` | in the child | its own task and stop reason | did the child finish? |
| `verify.gate` | around each check | what was checked, pass or fail | did anything confirm the work? |

Look at "path" in the fourth row. A test log of 2,000 lines belongs on disk, and the span keeps its place and size, as the loop does with its history ([post 09](hrn-009)). Otherwise your trace store becomes a second full window.

### Two rules that pull against each other

**Record at the boundary.** Store what really went into a tool and came out, and never the agent's summary of it. (Our script falls short here: it keeps only long results, and a call to an unknown tool leaves no span.) If a person approved different arguments from those that ran, you want to see both ([post 15](hrn-015)).

**Redact before you write.** A trace keeps the arguments of every call, and passwords travel in arguments. Our `redact` turns a key that begins with `sk-` into `[redacted]`. How much does that help? [`trace_gaps.py`](codebox) tries four secrets:

```text
an sk- key in a string    removed      {"command": "curl -H 'Bearer [redacted]' example.com"}
the same key, nested      STILL THERE  {"headers": {"auth": "Bearer sk-live-4f9a2c71"}}
a password in an address  STILL THERE  {"command": "psql postgres://app:hunter2@db/shop"}
a customer's name         STILL THERE  {"query": "orders of Anna Example"}
```

One out of four. It does not look at results or at the task either, so a key in a long tool output goes to disk as it is. Do not copy this function for real work. Redaction by pattern finds the secrets that somebody foresaw, and the safest text is the one you never stored. [Section 8](#8-sampling-retention-and-who-can-read-a-trace) comes back to that.

<details>
<summary>The official attribute names (checked on 24 December 2026)</summary>

OTel's conventions for generative AI (GenAI) moved to [a repository of their own](https://github.com/open-telemetry/semantic-conventions-genai), which had its first release, v0.1.0, on 21 November 2026. Spans and attributes are marked *Development*, so names still change: that release renamed `gen_ai.usage.cache_creation.input_tokens` to `gen_ai.usage.cache_write.input_tokens`, for example. Pin the version you follow.

A tool span should be called `execute_tool {gen_ai.tool.name}`, and a model call `chat {gen_ai.request.model}`. An agent's span has the operation `invoke_agent`. Arguments and results have the names `gen_ai.tool.call.arguments` and `gen_ai.tool.call.result`, both opt-in. Any OTel backend can draw any tree. One that knows these names can also fill its token and cost panels without your help. Our `agent.run`, `iteration`, `tool.args`, `outcome` and `stop.reason` are names of this series. In production, use the official ones where they exist and add your own beside them.

</details>

---

## 3. The stop reason and the gate outcomes

Two attributes do more for you than all the others. Both are easy to forget, because nothing breaks when they are missing.

### Why did it stop?

**`stop.reason`** stands on the root and is the first thing to read. [Post 19](hrn-019) counts it as part of the exit itself. It has the four exits of [post 03](hrn-003) and one more value:

- `completed`: exit (1), a final answer. It says that the agent finished, and not that the work is right.
- `max_iters`: exit (2), the cap on turns.
- `budget`: exit (3), the ceiling on tokens or time.
- `no_progress`: exit (4), the same calls again and again.
- `error`: the run raised an exception.

The last one needs care. If you set the reason where the loop returns, a run that raises never gets there, and your chart of stop reasons shows no crashes at all. So `trace_loop.py` starts with `error`, overwrites it when the loop returns, and writes it in a `finally` block, which Python also runs after an exception.

> **Predict first.** The computer runs out of memory, and the operating system kills the agent's process in the middle of the third tool call. Each span is written to a file when it ends. What does the file say about `agent.run`?
>
> - **A.** `stop.reason=error`, because of the `finally`.
> - **B.** The span is there, without a stop reason.
> - **C.** Nothing.

<details>
<summary>Check your prediction</summary>

**C.** A killed process does not run its `finally`. The root would have been written last, so it is missing. In [`trace_gaps.py`](codebox) seven spans are on disk, no root, and three of them name a parent that does not exist. A dashboard that counts root spans has never heard of this run.

</details>

Real exporters, the parts that send spans away, have the same gap and add one. They collect spans and send them in batches, and what waits in the batch dies with the process. [Claude's Agent SDK](https://code.claude.com/docs/en/agent-sdk/observability) sends every 5 seconds by default, and its page warns about it.

> **Tip.** Write one line when a run *starts*, too. Then a daily search for starts without an end finds the runs that were killed.

### Who decided?

**`outcome`** stands on each tool span. The four words are those of [post 14](hrn-014):

| `outcome` | Which layer decided | What it tells you if there are many |
|---|---|---|
| `blocked` | the deny-list hook ([post 13](hrn-013)), before the tool | the model keeps asking for something you have forbidden |
| `denied` | the permission table, or a person ([post 15](hrn-015)) | the agent wants more than its role allows |
| `refused` | the sandbox, inside the tool | the box is too small, or the run has gone wrong |
| `ok` | nothing stopped it | the call ran |

A hook decides before the tool and can write its own tag. A sandbox refuses *inside* the tool and returns an ordinary text. Unless the harness looks at that text, the refusal is filed as `ok`. This series made that mistake in its second build ([post 25](hrn-025)). In `trace_loop.py` it is the second line from the end that prevents it:

```python
            if DENY.search(str(args.get("command", ""))):        # the hook, before the tool
                outcome, observation = "blocked", "blocked by hook: destructive command"
            elif tool.name in SENSITIVE and not approver(tool.name, args):   # the approval gate, out of band
                outcome, observation = "denied", "denied by approver"
            else:
                observation = tool.run(args)                      # the sandbox refuses inside the tool
                outcome = "refused" if observation.startswith("blocked:") else "ok"   # a timeout, too
            span["outcome"] = outcome
```

It is a small repair with known holes. A command that the sandbox *kills* after five seconds returns `blocked: killed after 5 s`, and is filed as `refused` although it ran. A tool that raises an exception gets no outcome at all, only an error status. In a real harness, let the tool return its outcome in a field of its own, with a separate word for a timeout.

> **Watch out.** `ok` also hides the approvals. A call that a person has allowed looks like one that nobody was asked about. Add who approved it, what they were shown, and how long they took ([post 15](hrn-015)).

> **Find the mistake.** A weekly report says: "Eleven `blocked` and four `refused` spans. That makes fifteen security incidents, five more than last week." What is wrong with it?

<details>
<summary>Show the mistake</summary>

**It counts the locks that held.** Fifteen times a gate did its job, and that is worth a look: what was the agent trying, and what did it do next? The incident would be an `ok` on a call that should have been stopped, and the report has not searched for one.

</details>

---

## 4. The trace tree for one run

Now let's collect some runs. `trace_loop.py` sends six scripted ones through the loop of post 03, writes every span to a file, and prints only what it reads back. Models and tools are stand-ins, the seconds are simulated, and the token counts are our illustrative run: 6,000 for the first call, and 3,100 more for each one after it.

```text
run                        stop.reason iterations input tokens verify.gate  tool outcomes
1 gated, healthy             completed          6       82,500        pass  ok, blocked, refused, ok, denied
2 doom loop, exit (4) on   no_progress          3       27,300        none  2 ok
3 doom loop, exit (4) off    max_iters         12      276,600        none  12 ok
4 growing context               budget          7      107,100        none  6 ok
5 provider down                  error          2        6,000        none  ok
6 ungated answer             completed          2       15,100        none  ok
```

Run 1 is the figure at the top. Drawn against time, runs have shapes, and you can learn to see them before you read a word:

![Four runs from trace_loop.py as span strips on one time axis of seconds. The healthy run alternates model and tool spans and ends in a purple gate that passes. The doom loop repeats one read_file call twelve times with no gate and stops at the cap, max_iters. The ungated answer stops after two iterations with a dashed empty slot where the gate should be, completed. The growing-context run widens call by call until exit (3), budget, at 107,100 tokens.](diagrams/02-trace-shapes.svg)

*Four runs, four shapes. The third is recognised by what is missing.*

- **A doom loop** is a long tail of equal steps that comes to nothing.
- **A victory declaration** can hide in a short run that says `completed` and has no `verify.gate`. The gap is a suspicion. The proof is a later check that fails, as it does for run 6.
- **A growing context** shows in model calls that get longer and longer. Run 4 hits its ceiling.
- **A latency outlier** is one very wide bar, like the 7.8 seconds of `run_tests` at the top. It is no failure mode, only a slow tool or a generous timeout, and a matter for [post 23](hrn-023).

The remaining failure modes of post 05 have no typical outline. You find them in the attributes, or by comparing many runs ([Section 5](#5-reading-a-trace-to-localise-a-failure)).

### The token column

A loop sends its whole history again on every turn. So the input grows even in a healthy run, and here it grows evenly, by 3,100 tokens a call. Two departures from that line are worth a look:

- **A sudden step.** [`token_series.py`](codebox) lets call 6 send 66,000 tokens instead of 21,500, after 18,400 for call 5. Somebody has put a whole tool output into the window: open the tool span just before it. The 44,500 extra tokens are not sent once. They go out again with each of the seven calls from 6 to 12, which makes 311,500 more. The run sends over twice the 276,600 tokens that were planned.
- **A line that bends upwards.** Something that should have been shortened is being carried along, or a summary was added and the original stayed.

> **Watch out.** Do not estimate a run by its largest window. The twelve calls of run 3 send 276,600 tokens together, 6.9 times the 40,100 of the last one. With prompt caching most of them cost less ([post 09](hrn-009)). The official `gen_ai.usage.input_tokens` includes the cached ones, so record those separately too.

---

## 5. Reading a trace to localise a failure

The routine is always the same. Find the first span where the run left the right path, and ask which component owns that spot. Not the span where it *hurt*: at the airport that was Oslo.

Take run 3. The root says `max_iters`, twelve iterations, 276,600 tokens. Below it are twelve `read_file` calls with the same arguments, all `ok`. "The model got stuck," you might say, and blame the model.

But look at the second call. From there on the calls were identical, and a loop with a no-progress check would have ended at the third. This run had the check switched off. That is a missing exit in component 01, the loop. Run 2 shows it: the same script with the check on stops at iteration 3, after 27,300 tokens.

![Three panels. Trace: run 3's twelve identical read_file spans under a root ending max_iters at 276,600 tokens. Localise: identical signatures from iteration 2, owned by component 01, the loop, exit (4); with it on, the same script stops at iteration 3 on no_progress at 27,300 tokens. Ratchet: three teeth, a memory line, a pre-tool hook blocking a third identical call, and a reviewer check in which the replay joins the regression set, the first green and the other two purple.](diagrams/03-trace-to-ratchet.svg)

*From one bad run to a rule that stays. The three teeth of the ratchet are those of post 10.*

Once you know the owner, the failure can turn into the ratchet's three teeth: a line in the memory file ("if a call returns the same thing twice, try something else"), a hook that blocks the third identical call, and a check that replays run 3 and must stop by iteration 3. The line asks, and the hook enforces. Give a tool that polls, such as "is the build ready yet?", a longer window, or the hook will stop its patience as well ([post 03](hrn-003)).

This table does the same for the other modes:

| What you see in the spans | What it may be | Who owns the repair |
|---|---|---|
| `completed` without a `verify.gate`, and a later check fails | victory declaration | verification ([post 11](hrn-011)) |
| `completed` with steps of the plan still open, and a window that looks nearly full | context anxiety: the model believes that it is running out of room and wraps up early | context management ([post 09](hrn-009)) |
| the same call with the same result, turn after turn | doom loop | the loop's exit (4) ([post 03](hrn-003)) |
| one enormous step, and little around it | one-shotting | verification, as a planner, generator, evaluator split ([post 12](hrn-012)) |
| the same finding in the traces of many runs | silent drift | memory and hooks, the ratchet ([post 10](hrn-010)) |
| `ok` on a call that should have been stopped | destructive action | hooks and permissions ([post 13](hrn-013), [post 14](hrn-014)) |

A seventh pattern is not among the six: the steps are all done, but the late ones get worse as the window fills. That is **context rot**, and it also belongs to context management. Token counts alone show neither of the two. You need the plan, or somebody who judges the answers.

---

## 6. Trace context across processes and machines

Inside one process the tree builds itself. The tracer remembers which span is open, and a new one becomes its child. That holds for one call at a time. With threads or async tasks, our single stack hangs spans under the wrong parent or crashes, so do not copy it for those. OTel's library keeps the open span for each task. And a sub-agent often runs in a process of its own ([post 16](hrn-016)), perhaps on another machine ([post 17](hrn-017)). When your suitcase changes airlines, somebody has to copy the number onto the new tag.

For web requests this tag is standardised as the `traceparent` header of W3C's Trace Context (Recommendation, 23 November 2021), which [OTel](https://opentelemetry.io/docs/concepts/context-propagation/) uses too. It fits on one line:

```python
def make_traceparent(trace_id, span_id, sampled=True):
    """version 00, the 32-hex trace id, the 16-hex id of the parent span, flags 01 when sampled."""
    return f"00-{trace_id}-{span_id}-{'01' if sampled else '00'}"
```

The child takes the header apart, joins the trace that it names, and hangs its own span under the parent. In [`trace_context.py`](codebox), iteration 3 of an agent starts a sub-agent as a separate process and passes the header in an environment variable, four times in four ways:

![Four small trees, one per launch, from trace_context.py. Built when the child starts: subagent.run hangs under iteration 3 of the parent's trace. No header: the child is a root of its own, unconnected. Built once at start-up: the child hangs under iteration 1, in red. Queued: the child is a root of its own with a dashed link back to iteration 3.](diagrams/04-where-the-child-lands.svg)

*Where the child's span lands. The second and third are wrong, and neither raises an error.*

- **A child that stands alone** was never given the header. One run tells two stories that do not know each other.
- **A child under the wrong iteration** got a header that was built once, when the program started, and used again and again. The tree now claims that the work was handed out before anybody had asked for it. Build the header from the span that is open when the child starts.
- **Queued work** is different. If a job waits in a queue and may run after its parent has ended, a parent-child edge would tell a small lie. Give the job a root of its own and a **span link**, OTel's word for "this belongs to that one over there".

The habit is spreading. Claude's Agent SDK passes `TRACEPARENT` to the process that it starts, if your program has an OTel span open, and that process hands it on to its shell commands. The Model Context Protocol (MCP) has reserved the names `traceparent` and `tracestate` in a request's `_meta` field since its version of July 2026 (its proposal [SEP-414](https://modelcontextprotocol.io/seps/414-request-meta)).

<details>
<summary>Show the script's output, and how the child reads the header</summary>

```text
parent trace 6b0404f2b09490b86b01a1c12a3a2107; the sub-agent is launched from iteration 3, span 79827b7acaea0518
traceparent sent: 00-6b0404f2b09490b86b01a1c12a3a2107-79827b7acaea0518-01
launch                       same trace  child's parent        link
header built at spawn time          yes  iteration 3           none
no header sent                       no  none, a new root      none
header built at start-up            yes  iteration 1           none
queued: link, not parent             no  none, a new root      iteration 3
rejected headers (all-zero trace id, version ff, upper-case hex): None, None, None
```

The four fields are the version, the trace id, the parent's id and the flags. A header that breaks the rules counts as none, so the child starts a trace of its own:

```python
def parse_traceparent(header):
    """Return (trace_id, parent_id, sampled), or None for a missing or invalid header."""
    m = TRACEPARENT.match(header or "")
    if not m or m[1] == "ff" or set(m[2]) == {"0"} or set(m[3]) == {"0"}:
        return None
    return m[2], m[3], int(m[4], 16) & 1 == 1
```

</details>

### Many agents, several clocks

Without a common parent, as in a swarm, give each agent a trace of its own. In either case, put the agent, the task and the attempt number on every span.

Do not let several agents write to the same file. We let two processes on a Windows computer append 1,000 spans each to one file with our tracer, three times. Between 1,847 and 1,910 of the 2,000 lines arrived. Every line was readable, so nothing hinted at the missing ones. Use one file per process, or a collector, a program that receives the spans of all of them.

And do not sort spans from different machines by time. If the sub-agent's clock is 4 seconds behind, its work seems to begin before the run itself did. Parent ids keep the order of cause, and a duration is safe as long as one clock measured both ends.

> **Watch out.** Anybody can write a `traceparent`. One that arrives from outside may hang a stranger's work into your trace, or switch recording off by its last field. It is a label for finding things, and never a proof of who is calling.

---

## 7. Replays and regression detection

You have found the fault and repaired it. Will the repair work? You could wait for the next bad night. Or you take the recorded run, feed its task to the new harness, and answer each tool call from the recording. No files change and no email goes out. This is a **replay**.

The model in the middle is still live, and it may answer differently each time, even at temperature zero. That is fine. We are asking whether the new harness copes with the old situation, not whether it repeats the old words. Run it several times, because one good replay can be luck.

### The moment it asks for something new

A replay is faithful up to the first call that differs from the recording. You changed the harness, so such a call is the normal case. [`replay.py`](codebox) records four calls. The new harness makes the first two in the other order and adds a `lint` that nobody recorded:

```text
continuation                    right results  per call
in order, a list                      0 of 5  wrong result, wrong result, wrong result, wrong result, no recording
stop at the first divergence          0 of 5  diverged
by signature, stop on a miss          2 of 5  replayed, replayed, diverged
by signature, live on a miss          5 of 5  replayed, replayed, live, replayed, replayed
```

The first row is the trap. The recording is read like a list, from top to bottom, so each call gets the answer to somebody else's question, and nobody complains. The other three are honest, at different prices:

| When a call is not in the recording | You get | You pay | Good for |
|---|---|---|---|
| stop at the first difference | a cheap test that repeats exactly, tools included | a run that differs at step 1 tells you nothing | a repair that should change nothing before the fault |
| look up by **signature**, the tool's name with its arguments, and stop on a miss | the same calls in another order still work | some care with the lookup | most regression sets |
| look up by signature, and run the real tool on a miss | the run finishes | no two replays need be alike, and real effects | tools that only read, or that run in a sandbox ([post 14](hrn-014)) |

> **Watch out.** "On a miss, run the real tool" includes `send_email` and `deploy`. A replay of last week's run can send last week's mail again. For every tool that changes something, use a stand-in, and refuse whatever has none.

The lookup is a dictionary. Its key is made as post 03 makes a fingerprint, with sorted argument names:

```python
keyed = {json.dumps([n, a], sort_keys=True): r for n, a, r in recording}
```

> **Predict first.** A run called `run_tests`, which said "1 failed, 41 passed". It repaired the file and called `run_tests` again: "42 passed". You replay it with this dictionary. What does the *first* `run_tests` get?
>
> - **A.** "1 failed, 41 passed"
> - **B.** "42 passed"
> - **C.** Nothing, because the call is ambiguous.

<details>
<summary>Check your prediction</summary>

**B.** Both calls have the same key, and the later entry overwrites the earlier one. The new harness hears that all is well before it has touched anything. So keep a *list* of results for each signature and hand them out in turn. And a result belongs to the state of the world in which it was made: if the new run edits a different line, a recorded test result says nothing about it.

</details>

### What counts as passed

Since the path may change, do not compare the transcripts. Judge the **outcome**: was the task solved, and did the gate pass? [Post 22](hrn-022) is about such evaluations. If the result depends on files that really have to change, run the whole task in a fresh sandbox instead of a replay.

In this way you get a regression set that nobody had to invent. Each understood failure becomes a test, without the private data in it, and runs after every change. And because each root carries `harness.version`, you can compare versions as well: more turns per run, fewer gates passed, more tokens for each solved task. That is drift which no single trace shows.

---

## 8. Sampling, retention, and who can read a trace

Taken literally, everything so far says: keep every word of every run for ever. That is expensive, and hard to defend under any privacy law. The way out is to treat a trace as two things.

The **skeleton** holds names, times, token counts, stop reasons and outcomes. The **bodies** are the texts: prompts, arguments, results. In [`trace_loop.py`](codebox) the twelve-turn run 3 has a skeleton of 37 spans and 9,579 bytes, once the task and the arguments are taken out. Our script leaves both in. Its texts, by the rule of thumb of four characters a token, would be about 160,400 bytes, seventeen times as much. That is with every text stored once. Store the full input of every call, and you pay for 276,600 tokens instead of 40,100.

### Sampling: which bodies to keep

Keep every skeleton if you can. For the bodies you choose, which is called **sampling**. *Head-based* sampling tosses a coin when the run starts, and so throws away most of your failures along with the rest. *Tail-based* sampling decides at the end. Then keep the bodies of:

- each run that did not end with `completed`, and each one without a root;
- each run with a `blocked`, `denied` or `refused` span;
- each `completed` run without a passed gate;
- a small random share of the rest, to know what normal looks like.

> **Predict first.** You switch on the tail sampler of the OTel Collector with its default setting: it decides 30 seconds after the first span of a trace. The rule is "keep the trace if `stop.reason` is `error`". An agent works for 20 minutes and crashes. Is its trace kept?
>
> - **A.** No.
> - **B.** Yes, because tail-based sampling sees the end.
> - **C.** Only the root is kept.

<details>
<summary>Check your prediction</summary>

**A.** After 30 seconds there is no root yet and no stop reason, so the rule does not match and the trace is dropped, and usually what arrives later too. "Tail" means 30 seconds here, a sensible time for a web request. Raise [`decision_wait`](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor) above your longest run and pay for the memory, or store everything briefly and clean up afterwards.

</details>

### Retention: how long

Skeletons are small, and you need them for trends, so keep them for months. Bodies are for investigations. Pick a number of days, let a program delete them, and write the number down. LangSmith's cloud, for one, deletes ordinary traces [after 14 days](https://docs.langchain.com/langsmith/usage-and-billing) and marked ones after 180 unless you choose otherwise, though some metadata may stay (24 December 2026). If a person may ask you to erase their data, you also have to be able to find it.

Look at the defaults of your tools before the first real customer appears. They differ (checked on 24 December 2026):

- **OpenAI's Agents SDK** [traces from the start](https://openai.github.io/openai-agents-python/tracing/) and sends the traces to OpenAI, with the inputs and outputs of model and tool calls. One setting leaves the texts out, and another turns tracing off. The page does not say how long traces are kept.
- **Claude Code and Claude's Agent SDK** [send nothing by OTel](https://code.claude.com/docs/en/monitoring-usage) until you switch it on and name a destination. Tracing is still in beta. Prompts, tool arguments and results are left out unless you ask for each, but the user's email address is included when it is known.

OTel's own walkthrough names the same default, before it switches the texts on: "By default, no prompt content or tool arguments are captured with GenAI telemetry, as these can contain sensitive data" (["Inside the LLM Call"](https://opentelemetry.io/blog/2026/genai-observability/), 14 May 2026).

### Access: who may read it

A trace store holds customers' data, internal texts and each password that redaction missed. So whoever may not read the transcripts may not read the traces, and that goes for agents as well as people. Write down who has access to the bodies, and record who has looked. The agent whose run it was should be able to add spans, and not to change or delete them.

> **Good to know.** This caution has a price, as the next section shows. The texts that you leave out are often the ones that explain a failure.

---

## 9. Agents that read their own traces

A trace is data, so an agent can read it. Viv Trivedy counts "agents that analyze their own traces to identify and fix harness-level failure modes" among the open problems, as Addy Osmani reports (["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/), 19 April 2026). How good are they at it?

> **Predict first.** Researchers collected 220 failed runs from three agent systems. Experts marked the decisive wrong step in each. The best method that only read the full trace, and was told the correct answer to the task, found that step in what share of the runs?
>
> - **A.** About 30%
> - **B.** About 60%
> - **C.** About 90%

<details>
<summary>Check your prediction</summary>

**A.** It was 30%. The responsible agent or component was easier, with 66% (Chen et al., [TraceElephant](https://arxiv.org/abs/2604.22708), April 2026). Without the correct answer, which you seldom have, the step was found in 26%. Trying out repairs in the running system raised the 30% only to 33%.

</details>

The same study measured what a good record is worth. Without the *inputs* of each step and the data about the system, the 30% fell to 17%. So log what the model saw, and not only what it said.

An earlier benchmark with 127 systems had reported 14% for the step (Zhang et al., [Who&When](https://arxiv.org/abs/2505.00212), 2025). Another group says that such low numbers come largely from the test, which accepts a single step as the right one (In et al., [MP-Bench](https://arxiv.org/abs/2603.25001), March 2026). They asked three experts about 289 runs. Of all steps that at least one expert blamed, all three agreed on only 16%. Perhaps "the" faulty step does not always exist.

That speaks for a modest job. An **analysis agent** reads a failed trace, and the list of eleven components beside it, and has to answer with three things:

- **the span** where the run first left the path, by its id, so that you can check it;
- **the component** that owns the repair, one of the eleven, so that "improve the prompt" is not always the answer;
- **the rule** that would have prevented it: a memory line, a hook or a reviewer check.

This is a proposal, and a person or a stricter gate decides on it ([post 15](hrn-015)). Agents tend to be generous when they grade their own work ([post 11](hrn-011)), and here they grade the machine they run in. Enforce it with permissions too: the analysis agent can read traces and write proposals, and has no right to change the harness.

> **Watch out.** A trace contains web pages and emails that strangers wrote, and one of them may hold instructions for whoever reads it. For the analysis agent, a trace is untrusted input ([post 14](hrn-014)).

Single verdicts are shaky, and a pile of them can still help. Group a week of failures by component, count, and read a few of each group yourself. If "the loop's exits" leads the list, you know where to spend Monday. A harness that carries out its own repairs would be the next step. For now, we would keep the gate.

---

## 10. A minimal do-it-yourself stack

You can start without buying anything. The core is a wrapper around the loop. In `trace_loop.py` the loop of post 03 stays untouched: one class wraps the model and opens the `iteration` and `model.call` spans, one function wraps each tool, and this one owns the root:

```python
def traced_run(tracer, clock, model, tools, task, *, check=None, **limits):
    """One instrumented run: the root span, the loop, the gate after a final answer, stop.reason in a finally."""
    root = tracer.start("agent.run", task=task, **{"harness.version": VERSION})
    stop, status, traced = "error", "error", TracedModel(model, tracer, clock)
    try:
        result = run(traced, tools, task, **limits)
        stop, status = result.stop_reason.value, None
        tracer.close_children(root)
        if check is not None and stop == "completed":
            what, passes = check
            with tracer.span("verify.gate", **{"verify.check": what}) as gate:
                clock.advance(1.2)
                gate["outcome"] = "pass" if passes(result.answer) else "fail"
        return result
    except BaseException:
        status = "error"                                          # also when the check itself raised
        raise
    finally:
        root["attributes"]["stop.reason"] = stop                  # set even when the run raised
        root["attributes"]["gen_ai.usage.input_tokens"] = traced.tokens
        tracer.end(root, status)
```

> **Tip.** The first test for a tracer is a run that fails. Raise an exception in a tool, let the check fail, kill the process, and look at what the file says about each.

For more than one process, use OTel's library and send the spans to a backend. Two that you can host yourself are [Langfuse](https://langfuse.com/docs), open source under the MIT licence apart from its enterprise folders, and [Phoenix](https://arize.com/docs/phoenix), whose source is available under the Elastic License 2.0. Both accept OTel traces.

<details>
<summary>The same wrapper with OpenTelemetry's Python library</summary>

We have not run this block. It follows the library's documentation, and `classify` stands for the tagging of Section 3.

```python
from opentelemetry import trace

tracer = trace.get_tracer("harness")

with tracer.start_as_current_span("agent.run") as run_span:
    run_span.set_attribute("harness.version", HARNESS_VERSION)
    stop_reason = "error"
    try:
        for i in range(1, MAX_ITERS + 1):
            with tracer.start_as_current_span("iteration") as it:
                it.set_attribute("iteration.index", i)
                with tracer.start_as_current_span("model.call") as m:
                    reply = model.call(messages)
                    m.set_attribute("gen_ai.operation.name", "chat")
                    m.set_attribute("gen_ai.usage.input_tokens", reply.input_tokens)
                messages.append(reply.as_message())   # the assistant turn, before any tool result
                if reply.is_final:
                    stop_reason = "completed"
                    break
                for call in reply.tool_calls:
                    with tracer.start_as_current_span(f"tool.{call.name}") as t:
                        t.set_attribute("gen_ai.operation.name", "execute_tool")
                        t.set_attribute("tool.args", redact(call.args))
                        observation = registry.dispatch(call.name, call.args)
                        t.set_attribute("outcome", classify(observation))
                    messages.append(tool_result(call, observation))
        else:
            stop_reason = "max_iters"
    finally:
        run_span.set_attribute("stop.reason", stop_reason)
```

Three details matter. The model's reply is appended before the tool results, because Anthropic's message format wants each result to answer a call in the turn before it. `start_as_current_span` records an exception and sets the error status by itself. It stores the error's text and stack trace too, past `redact`. And the `else` of the `for` loop runs only if the turns ran out, so an exception keeps `error`.

</details>

Build #2 of [post 25](hrn-025) has a smaller tracer in memory. One of its tests checks the shape of the tree, and another that a refusal is *called* a refusal. You need both kinds.

---

## 11. Make it run

The five scripts are in the [code panel](codebox). They run offline with Python's standard library. Start with [`trace_loop.py`](codebox), which also prints run 1 as an indented tree, and then [`trace_gaps.py`](codebox) for what the tracer misses. [`trace_context.py`](codebox), [`replay.py`](codebox) and [`token_series.py`](codebox) belong to Sections 6, 7 and 4.

One detail in the table of Section 4 looks like an error and is none. Runs 2 and 4 have one tool span fewer than iterations. The loop of post 03 checks exits (3) and (4) after the model has answered and before the tools run, so the last request was paid for and never carried out.

## Case file: minus five on paper

The ice rink below is invented, and so are its numbers. The rules come from this post.

You run a small ice rink. At night an agent looks after the cooling. After closing time it lets the ice get a little warmer to save electricity, and at four in the morning it cools it down again. On Tuesday at seven, eleven children in skates stand at the edge of something that looks like ice and behaves like porridge. The agent's report says: "Cooling restored at 04:00. Ice ready at minus five."

Its trace of the night, with the results of the calls:

| Time | Span | Outcome | Result |
|---|---|---|---|
| 22:04 | `tool.read_ice_temp` | `ok` | -5.2 °C |
| 22:06 | `tool.set_cooling` "night" | `ok` | set to night |
| 04:00 | `tool.set_cooling` "day" | `ok` | rejected: between 23:00 and 05:00 the duty technician must confirm |
| 04:02 | `tool.read_ice_temp` | `ok` | -3.1 °C |
| 04:03 | `model.call` | | "Cooling restored at 04:00. Ice ready at minus five." |

The root says `completed`. There is no `verify.gate`.

> **Case question 1.** Where did this night first leave the right path?
>
> - **A.** At 22:06, when the agent let the ice get warmer.
> - **B.** At 04:00, when a rejection was filed as `ok`.
> - **C.** At 04:03, when the agent wrote a false report.

<details>
<summary>Check your answer</summary>

**B.** The night setting at 22:06 was the plan. At 04:00 the cooling system refused, politely and in a sentence, and the harness recorded a success. The report at 04:03 is where it hurts: a victory declaration that nothing checked. It needs a repair too, but the ice was lost at 04:00.

</details>

> **Case question 2.** Which change do you make first?
>
> - **A.** A line in the prompt: "Always make sure that the cooling is really back on."
> - **B.** Remove the technician's confirmation, so that the agent can act alone at night.
> - **C.** The tool returns a rejection in a field of its own. Before the run may end, code reads back the cooling's setting, and phones the technician if it still says "night".

<details>
<summary>Check your answer</summary>

**C.** Now the trace no longer says `ok`, and a wrong night cannot end quietly while somebody can still act. A asks the agent to check, and on Tuesday it had read -3.1 and written "minus five". B removes a gate that did its job. Perhaps the rule needs another hour, but that is a decision for the people who know the machines.

</details>

> **Case question 3.** Before Wednesday, you want to replay the night with the new harness. `set_cooling` is now called with one more argument, so it is not in the recording. What do you do on this miss?
>
> - **A.** Answer from a stand-in rink that rejects as the real one did, and check that the harness would phone the technician.
> - **B.** Let the call through to the real cooling, so that the run can finish.
> - **C.** Give it the next recorded result, because the order of the calls is the same.

<details>
<summary>Check your answer</summary>

**A.** The replay should show that the new harness notices the rejection and calls for help. A stand-in shows that without touching anything. B changes the temperature under Tuesday afternoon's skaters. C happens to fit here, and it stops fitting with the first additional call.

</details>

<details>
<summary>Close the case</summary>

The replay passes five times out of five, and on Wednesday the technician's phone rings at 04:01. They confirm, the ice is at minus five by seven, and the technician asks whether the whole thing could start at five past five instead. It can.

Then you search the old traces for results that begin with "rejected" and an outcome of `ok`. It is there on every night for five weeks. Until Tuesday it had been freezing outside, and the ice held by itself. The weather had been covering for the fault. The replay stays in the regression set, without the technician's telephone number.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Setting the stop reason where the loop returns, and counting on `finally` for a process that was killed.
2. Filing a refusal, a timeout or a silent approval as `ok`.
3. Building the trace header once, at start-up.
4. Replaying by position, or letting a replay call real tools.
5. Deciding what to keep before the run has ended.
6. Trusting one redaction pattern, and forgetting who can read the store.
7. Letting an agent that reads traces change the harness.

---

## Further reading

- OpenTelemetry, ["Semantic conventions for generative AI"](https://github.com/open-telemetry/semantic-conventions-genai) (v0.1.0, November 2026): the official names.
- OpenTelemetry blog, ["Inside the LLM Call: GenAI Observability with OpenTelemetry"](https://opentelemetry.io/blog/2026/genai-observability/) (14 May 2026): spans for agents, models and tools in practice.
- W3C, ["Trace Context"](https://www.w3.org/TR/trace-context/) (Recommendation, 23 November 2021): the `traceparent` header.
- Anthropic, ["Observability with OpenTelemetry"](https://code.claude.com/docs/en/agent-sdk/observability) and OpenAI, ["Tracing"](https://openai.github.io/openai-agents-python/tracing/): two kits and their defaults.
- Chen et al., ["Seeing the Whole Elephant"](https://arxiv.org/abs/2604.22708) (April 2026), and In et al., ["Rethinking Failure Attribution in Multi-Agent Systems"](https://arxiv.org/abs/2603.25001) (March 2026): two views on finding the faulty step.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): Trivedy's open problems.

---

## What to read next

- **[Post 22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B](hrn-022):** how to judge outcomes, which a replay needs, and how to compare two harnesses.
- **[Post 25 - Build #2: add hooks, sandbox, and sub-agents](hrn-025):** a tracer around hooks, a sandbox, an approval gate and a sub-agent, with tests on what the trace says.
