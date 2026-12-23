# 03 - The agent loop: ReAct, control loops, and stopping

> **TL;DR.** An agent is a model in a loop: it asks for a tool, the harness runs the tool, and the model reads the result and goes on. We build that loop in sixteen lines, on the wire format of the Anthropic Messages application programming interface (API). Then we meet the two things that make it harder than it looks: the model forgets everything between two calls, and it is a poor judge of when to stop. So we give the loop four ways to end, and we work out what each of them does not protect you from.

![A clockwise cycle of reason in blue, act in orange and observe in green. After each model call a purple stop check leads to four exits in order: final answer, iteration cap, budget and no progress, each with the condition that fires it and the setting in the post's project.](diagrams/01-agent-loop.svg)

*The loop has three steps. Most of the engineering is in the four exits, and only the first of them means the work may be done.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **The loop is short.** Call the model, run the tools it asks for, append the results, call again. The version here has sixteen lines.
- **Every tool call gets an answer with its id.** All answers of one turn go back in one user message, and a failed tool is reported there instead of ending the run.
- **"No tool call" does not mean "finished".** A response can also be cut off, refused or paused. Read the field `stop_reason`.
- **The model remembers nothing.** The harness sends the whole history on every turn, so late turns cost more than early ones.
- **A cap on turns does not cap the bill.** In our example, three runs under the same cap of 12 differ five-fold in input tokens.
- **A detector for repeated calls also stops an agent that waits for a build.** Compare the results as well as the calls.
- **Streaming starts a tool earlier only if the response goes on after the call.**

**Have ten minutes?** Read [Section 4](#4-how-the-api-signals-an-exit) for the exit that is most often wrong, [Section 7](#7-stopping-is-the-hard-part) for all four, and [Section 8](#8-sizing-the-cap-and-the-budget) for the bill.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 02 - The anatomy of a harness](hrn-002).
>
> **Safe to skip?** You can skip this post if you can already write a tool-calling loop that answers every `tool_use` block by id, stops on a terminal `stop_reason` rather than on a missing tool call, and carries a cap, a budget and a no-progress check that does not kill an agent polling a build.
>
> **After reading, you will be able to:**
>
> - Write the minimal reason, act, observe loop over a provider API, answering every `tool_use` block by id in one user message of results.
> - Act on every `stop_reason` value, and take the final-answer exit on a terminal stop reason rather than on a missing tool call.
> - Explain why the model is stateless, what the loop must carry and re-send on every turn, and what re-sending a growing history costs in tokens.
> - Implement the four exits in order, size the cap and the budget from a run's token arithmetic, and detect no progress without killing a polling agent.
> - Choose between batch and streaming turns, and say what streaming does and does not buy a loop.

---

## 1. The question: what turns a model call into an agent?

You are on a treasure hunt through an old town, with a radio in your hand. Your partner sits at home with a shelf of books and is brilliant at riddles. "Look under the third bench by the fountain," says the radio. You look, and you find a brass key. You call back: "There is a key." The radio crackles. "Who is this, please?"

Your partner forgets everything between two calls. So you keep a notebook, and you begin each call by reading it out from the first line. The hunt works. It also gets slower with every call, and one question stays open: when do you go home?

A large language model (LLM) is that partner. One call takes messages in and returns one response. A **loop** turns it into an agent: if the response asks for a tool, run it, hand back the result, and call again. In the map of [post 02](hrn-002), the loop is the component at the centre.

The pattern is called **ReAct**, for *reason and act* ([Yao et al., 2023](https://arxiv.org/abs/2210.03629)). One turn has three moves:

- **Reason.** The model reads everything so far and either calls a tool or gives a final answer.
- **Act.** The harness runs the tool: a command, a service, a file to read.
- **Observe.** The harness puts the result into the conversation, where the model reads it on the next turn.

The authors tried it on questions and fact checks with a simple Wikipedia API (HotpotQA and FEVER), and on two interactive benchmarks. There, with one or two examples in the prompt, it beat imitation and reinforcement learning by 34 points of success rate (ALFWorld) and 10 points (WebShop).

In 2023 this was a *prompting format*. The model wrote `Thought:` and `Action:` as plain text, and the harness parsed the action and appended an `Observation:`. The pattern has survived and the parsing has not: today's APIs return tool calls as structured blocks.

> **Good to know.** Not every task needs a loop. In Anthropic's ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (19 December 2024), workflows are "systems where LLMs and tools are orchestrated through predefined code paths", and agents are "systems where LLMs dynamically direct their own processes and tool usage". The article advises "finding the simplest solution possible, and only increasing complexity when needed", and it keeps agents for open-ended problems whose number of steps you cannot predict. [Post 16](hrn-016) applies the same advice to the number of agents.

The same article says that it is common to include "stopping conditions (such as a maximum number of iterations)". We will argue that these conditions are the main design surface of the loop. To see it move first, open the [animated version](diagrams/06-the-loop-turning.svg), which lights up one stage at a time.

---

## 2. The minimal control loop

Here is the whole loop, from [`minimal_loop.py`](codebox). It is the `run()` of the post's project with exits (3) and (4) taken out. The model is scripted, so it runs offline and without an API key. (Some printed output calls the project "the companion".)

```python
def run(model, tools, task, *, system=None, max_iters=12):
    tool_map = {t.name: t for t in tools}
    messages = [{"role": "user", "content": task}]
    for step in range(1, max_iters + 1):
        resp = model.respond(system, messages, tools)          # REASON
        messages.append({"role": "assistant", "content": resp.content_blocks})
        if resp.is_final():                                    # exit (1): a final answer
            return resp.text, messages
        results = []
        for tu in resp.tool_uses:                              # ACT
            tool = tool_map.get(tu.name)
            output = tool.run(tu.input) if tool else f"error: unknown tool '{tu.name}'"
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": output})
        messages.append({"role": "user", "content": results})  # OBSERVE
    return "stopped: hit max_iters", messages                  # exit (2): the backstop
```

`messages` is the notebook. There are two ways out so far: a final answer, which is what we want, and a `for` loop that runs out of turns.

> **Predict first.** The model asks for one tool on each of its first three turns and answers on the fourth. How many messages does the list hold at the end?
>
> - **A.** 4
> - **B.** 8
> - **C.** 7

<details>
<summary>Check your prediction</summary>

**B.** The task is one message. Each of the three tool turns adds two: what the model said, and what the tools returned. The answer adds the last one, so we have $1 + 3 \times 2 + 1 = 8$. If you said 7, you probably left out the task or the answer. The list grows by a pair on every tool turn, and Section 8 shows what that costs.

</details>

---

## 3. Where the loop lives: one turn on the wire

"Put the result into the conversation" sounds harmless. It is also the part of the loop where the provider has strict rules. This is one turn of the project's demo as it travels over the wire: what the model returned, and what the harness sent back.

```text
answer: The result is 20.  (4 messages, 2 model calls)

{"role": "assistant", "content": [{"type": "text", "text": "I'll compute that."}, {"type": "tool_use", "id": "tu_1", "name": "calculator", "input": {"expression": "(2 + 3) * 4"}}]}
{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu_1", "content": "20"}]}
```

Two rules come from the API (Anthropic, ["Handle tool calls"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls), 2026).

**Every tool call is answered by id.** The `tool_use` block has an `id`, and the `tool_result` repeats it in `tool_use_id`. Matching by tool name breaks as soon as one turn calls the same tool twice. The result travels in a message with `"role": "user"`, because this API has no separate role for tools.

**All results of one turn go back in one message,** directly after the turn that asked for them. Results come first. Text in front of them is an error, and the page on [stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) advises against text directly after them, because the model can then end its turn with an empty response.

> **Watch out.** One message per result looks tidy, and Anthropic calls wrong formatting of this kind the most common issue with parallel calls. Such a history "teaches" the model to stop asking for several tools at once (["Parallel tool use"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use), 2026). Your runs get slower, and nothing in the trace says why.

The third rule is our own: **a tool never raises into the loop.** If a tool fails, or the model invents one, the failure goes back *as the observation*. The model reads it and can correct itself. An exception that escapes ends the run on one bad argument, and takes the transcript with it. This is [`tool_errors.py`](codebox):

```python
def call_tools(tool_uses, tool_map):
    results = []
    for tu in tool_uses:
        tool = tool_map.get(tu.name)
        if tool is None:                      # the model invented a tool
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": f"error: unknown tool '{tu.name}'", "is_error": True})
            continue
        try:
            output = tool.run(tu.input)
        except Exception as e:                # the tool failed; the run has not
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": f"error: {e}", "is_error": True})
            continue
        results.append({"type": "tool_result", "tool_use_id": tu.id, "content": output})
    return results
```

The flag `is_error` tells the model that a call failed or was invalid. The project is simpler: it does not catch a tool's exception, and its calculator and its unknown-tool branch return an error text without the flag. [Post 06](hrn-006) adds the gate in front, which rejects a malformed call before it reaches the tool.

<details>
<summary>Show the script's output</summary>

One turn asks for three things: a sum, a file that does not exist, and a `search` tool that nobody offered.

```text
{"type": "tool_result", "tool_use_id": "tu_1", "content": "20"}
{"type": "tool_result", "tool_use_id": "tu_2", "content": "error: [Errno 2] No such file or directory: 'no/such/file.txt'", "is_error": true}
{"type": "tool_result", "tool_use_id": "tu_3", "content": "error: unknown tool 'search'", "is_error": true}
one user message, 3 results, ids ['tu_1', 'tu_2', 'tu_3']
companion calculator on 1 / 0: 'error: division by zero'
```

</details>

---

## 4. How the API signals an exit

The `is_final()` of Section 2 asks one thing: did the model request a tool? If not, the loop takes the text as the answer. That is short, and it is wrong in a way that no error reports.

Each complete response carries a field `stop_reason`, which says *why* the model stopped. Anthropic's page ["Stop reasons and fallback"](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) lists nine values (checked on 23 December 2026):

| `stop_reason` | What happened | What the loop should do |
|---|---|---|
| `end_turn` | The model finished on its own. | Take exit (1): this is the answer. |
| `tool_use` | The model asked for one or more tools. | Run them, append the results, keep looping. |
| `max_tokens` | The response hit the `max_tokens` ceiling. | It is cut off. Raise the ceiling or continue the response. |
| `stop_sequence` | A stop string that you configured appeared. | End the turn, and read `stop_sequence` to see which one. |
| `refusal` | The model declined to respond. | Read `stop_details` for the category. Retry on a fallback model, or report it and stop. |
| `pause_turn` | A tool loop on the provider's side reached its iteration limit. | Send the assistant content back as it is to continue. |
| `model_context_window_exceeded` | The response filled the context window. | Treat it as cut off, and manage the context ([post 09](hrn-009)). |
| `server_timeout` (beta) | A resumable request reached the server's timeout. | Treat it as cut off, and resume if `stop_details` allows it. |
| `schema_enforcement_failed` | In rare cases, the output does not match your schema. | Discard it, and do not run its tool calls. |

The row that bites is `max_tokens`. A text that is cut off contains no tool call. The simple loop therefore hands your user half a sentence as the final answer, with no error anywhere. The reason sits in the response, unread.

> **Find the mistake.** A colleague agrees that the field matters and changes exit (1) to this:
>
> `if resp.stop_reason != "tool_use": return resp.text`
>
> The loop now reads `stop_reason`. What is still wrong?

<details>
<summary>Show the mistake</summary>

**It lists the one reason to go on, and treats all others as success.** A refusal, a pause and a truncated text are all "not `tool_use`", so they still leave as answers. Turn the test round: name the values that *are* an answer. A value that the provider adds next year then counts as "not finished", which is the safe side to be wrong on.

</details>

So exit (1) asks for a **terminal** stop reason, one that means the model really finished. This is [`stop_reasons.py`](codebox):

```python
TERMINAL = {"end_turn", "stop_sequence"}


def is_final(resp) -> bool:
    return resp.stop_reason in TERMINAL and not resp.tool_uses
```

The script tries both checks on the first seven values of the table. They disagree on four: the simple check takes `max_tokens`, `refusal`, `pause_turn` and `model_context_window_exceeded` for answers.

<details>
<summary>Show the script's output</summary>

```text
stop_reason                     tool call  naive: answer?  is_final():
end_turn                               no             yes          yes
tool_use                              yes              no           no
max_tokens                             no             yes           no
stop_sequence                          no             yes          yes
refusal                                no             yes           no
pause_turn                             no             yes           no
model_context_window_exceeded          no             yes           no
the naive check takes 4 non-answers as answers: max_tokens, refusal, pause_turn, model_context_window_exceeded
```

</details>

A "no" from `is_final()` says only that this is not an answer. The loop still needs a branch for each remaining row, and it should run tools only on `tool_use`: a response that is cut off can contain half a tool call.

> **Watch out.** Our project uses the simple check, and its `ModelResponse` does not even carry `stop_reason`. A scripted model never gets cut off, so the offline tests could not notice. Read the project as the teaching version, and ship the check above.

One exception to `end_turn`: Anthropic's [async tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/make-tool-calls-async) let you answer a slow call with "still running". The model can then end its turn while that call is open, and the loop has to wait for the result.

---

## 5. The model forgets, the loop remembers

Back to the radio. The model has **no memory between calls**. What feels like one conversation is made by the harness, which keeps the list of messages and **re-sends all of it on every turn**. The figure shows what the project's loop sent on the three calls of one run.

![Three requests of one scripted run side by side, each the same head of tools and system prompt followed by the messages so far: one on call 1, three on call 2, five on call 3. The model keeps nothing; each response it returns is appended and re-sent.](diagrams/02-history-resent.svg)

*Each request is the one before it plus one pair of messages. The model sees only what is in the column.*

This is a statement about the *model*. The service around it can keep things: a cached part of the request for minutes, or a whole session in a managed runtime such as Claude Managed Agents ([post 23](hrn-023)). There, the provider runs the loop. The harness has moved house, and it has not disappeared.

Three consequences shape the rest of the series:

- **The history only grows.** Unmanaged, it fills the context window, and the quality of the answers falls. This is *context rot*, described in [how LLMs read context](ctx-003) and [context failure modes](ctx-006) in *Context Engineering*. Keeping it small while the agent runs is the work of [post 09](hrn-009).
- **What must survive belongs on disk.** If the process dies, the list in memory is gone. [Post 08](hrn-008) puts durable state into files, git and handoff notes.
- **Prompt caching starts to matter.** If you ask for it, the provider stores the beginning of a request and charges less for reading it again, as long as it is *exactly* the same. The parts are rendered in the order tools, then system prompt, then messages. If you only ever append, the whole earlier part can be reused ([the economics of context](ctx-005) in *Context Engineering*).

> **Watch out.** It is tempting to put the current time into the system prompt. It changes on every call, and with it everything that follows: the cached history no longer matches, cache reads vanish from your usage figures, and the bill rises. A tool list in a new order does the same from the very first token.

Treat the loop's own state with the same care. Save the messages, the step counter and the tokens spent after each turn, and a run that was killed can go on at step $k$ with its budgets intact, once any open tool call has its answer. That is why the project's `Result` carries `transcript`, `iterations` and `tokens_used`: every exit returns a reason *and* a state.

The model keeps no state, and it is not deterministic either, because sampling can give the same messages a different response. The loop is the stateful machine around it.

---

## 6. What the loop carries between turns

What should stand in the notebook? Three things travel after the tools and the system prompt:

- **The message history:** the task, and each `tool_use` with its `tool_result`. This is the backbone.
- **Tool results,** appended as observations. A long one, such as a build log of 2,000 lines, is better *offloaded*: write it to disk and leave a pointer in the history. [Post 09](hrn-009) shows how.
- **A scratchpad, if you like:** a plan or notes that the model writes and reads again, so that its intention survives a long detour. Scratchpads belong to the [write strategies](ctx-008) in *Context Engineering*.

> **Predict first.** On turn 2 your agent reads that the museum closes at five. On turn 9 it plans a visit at six. Where do you look first?
>
> - **A.** In the request that was sent on turn 9.
> - **B.** In the model's settings, because it is ignoring facts.
> - **C.** In the result that the tool returned on turn 2.

<details>
<summary>Check your prediction</summary>

**A.** For the model, turn 2 exists only if it is in the messages of turn 9. If the closing time is missing there, the harness dropped it, and no setting of the model will bring it back. If it is there, you can start to suspect the model. The result of turn 2 was fine, because the agent read it correctly at the time.

</details>

---

## 7. Stopping is the hard part

When do you go home from a treasure hunt? When your partner says that you have found it. Or after twenty calls, as agreed. Or when the battery is nearly empty. Or when you are standing at the same fountain for the third time.

An agent without supervision fails in two expensive directions: it stops too early with half the work done, or it does not stop. So a production loop carries four exits, numbered in the same way throughout this series.

**(1) Final answer: the exit the loop is for.** The model has finished, shown by a terminal `stop_reason` and no tool call. Whether the work is *correct* is a separate question, for [post 11](hrn-011). A model that only declares victory is the first failure mode of [post 05](hrn-005).

**(2) Iteration cap.** A hard ceiling on the number of turns, so that a loop which never reaches (1) still ends. If (1) is the only exit, something outside the harness has to kill a run that never finishes.

**(3) Budget.** A ceiling in tokens or wall-clock seconds, because one turn can be cheap and the next one enormous.

**(4) No progress.** An agent can look busy, with a tool call on every turn, while it runs the same failing command again and again. This exit watches the last $N$ turns for repetition.

Each exit limits one thing and leaves others open:

| Exit | What it bounds | What it does not bound | How to set it |
|---|---|---|---|
| (1) final answer | nothing: it is the goal | whether the work is *correct* | verify it ([post 11](hrn-011)) |
| (2) iteration cap | turns | tokens, seconds, money | well above the turn count the task class needs |
| (3) budget | spend | turns, thrashing | what one run of this task is worth |
| (4) no progress | repetition | slow but genuine progress | a window of $N$ identical turns |

The order of the checks matters too. Look at (1) first, or a guard cuts off a run that has just succeeded. Then come (3) and (4), and (2) is last.

> **Watch out.** Check the budget *before* the call that would break it. Our project adds up the tokens after a call that it has already paid for. With 50 tokens a turn and a budget of 120, it stops on turn 3 with 150 spent, a quarter too much. In a long run, that one extra turn is tens of thousands of tokens. [Post 19](hrn-019) reserves before it spends, and treats every guard exit as a handoff that can be resumed.

Why so much weight on stopping? Faros AI's [guide to harness engineering](https://www.faros.ai/blog/harness-engineering) (22 May 2026) lists failure modes "inherent to AI models but solvable at the harness level", which it credits to Anthropic's research. Two of them are exits taken too early. In victory declaration, "Agents frequently mark a task complete without verifying the outcome". In context anxiety, models "rush to finish" as the window fills up.

Faros gives no frequencies. That the exits are the loop's main design surface is therefore our argument, drawn from the failures that people have named, and not a measurement.

---

## 8. Sizing the cap and the budget

A cap of 12 sounds like cost control. Let's see how much control it gives. We take the running example that [post 23](hrn-023) sets out in full, with illustrative sizes: the first request sends 6,000 input tokens, and each turn adds about 3,100, the response and its result. Request $n$ sends $6{,}000 + 3{,}100(n - 1)$ tokens, and the twelfth sends 40,100. We pay for the *sum* of all requests.

> **Predict first.** One run answers at iteration 6. Another needs all 12, so it takes twice as many turns. How many input tokens does it send, compared with the first?
>
> - **A.** Twice as many
> - **B.** About five times as many
> - **C.** More than three times as many

<details>
<summary>Check your prediction</summary>

**C.** The requests rise evenly, so the total is their number times the average of the first and the last. Six requests send $6 \times (6{,}000 + 21{,}500) / 2 = 82{,}500$ tokens. Twelve send $12 \times (6{,}000 + 40{,}100) / 2 = 276{,}600$, which is 3.35 times as many. The second half of a run is the expensive half, because each of its requests carries the first half along.

</details>

[`run_cost.py`](codebox) adds a third run. It also goes to the cap, and on turn 5 it reads a log of 20,000 tokens. The log is not read once. It joins the history and is sent again on the seven requests that follow, which adds $7 \times 20{,}000 = 140{,}000$ tokens.

| Run, `max_iters=12` | Turns | Input tokens sent | At 3 dollars per million |
|---|---|---|---|
| answers at iteration 6 | 6 | 82,500 | 0.25 |
| runs to the cap | 12 | 276,600 | 0.83 |
| runs to the cap, with the log | 12 | 416,600 | 1.25 |

The price is 3 dollars per million input tokens, the Claude Sonnet 4.6 input rate on Anthropic's [pricing page](https://platform.claude.com/docs/en/about-claude/pricing) (checked on 23 December 2026), without caching. Newer models have other rates, and the ratios between the rows stay the same.

<details>
<summary>Show the script's output</summary>

```text
run, max_iters=12                                 turns  input re-read  at $3/M
answers at iteration 6                                6         82,500     0.25
runs to the cap                                      12        276,600     0.83
runs to the cap, one 20,000-token log at turn 5      12        416,600     1.25
request 1: 6,000  request 12: 40,100  log re-sent on 7 turns: +140,000
row 3 / row 2: 1.51   row 3 / row 1: 5.05
```

</details>

![Dashed illustrative curves of input tokens re-read against turn for three runs under a cap of 12: answering at iteration 6 stops at 82,500; running to the cap reaches 276,600; the run with a 20,000-token log at turn 5 bends away and reaches 416,600.](diagrams/03-run-cost.svg)

*Every turn reads the turns before it again, so the curves bend upwards. One large observation lifts every later turn.*

Three runs, one cap, and a five-fold spread. The last two even have the same number of turns, and one costs half as much again. **The cap bounds turns, and the bill does not follow turns.** That is why we need exit (3).

> **Tip.** Set `max_iters` well above the number of turns that such tasks need, measured from their traces. The project's 12 is a demo number. A cap "low to be safe" cuts off ordinary long runs, and your team then looks for a fault in the model that is really a setting. When a run does hit the cap, read it like a bug report: it needed more room, or it was never going to finish.

---

## 9. No-progress detection without false positives

How does a program notice that somebody is standing at the same fountain again? The cheapest way is a **fingerprint**: turn the tool calls of each turn into a string, keep the last $N$ strings, and stop when they are all the same. [`no_progress.py`](codebox) restates the project's check:

```python
def signature(tool_uses):
    """A stable fingerprint of a turn's tool calls, the same as the project's _signature."""
    return json.dumps([[tu.name, tu.input] for tu in tool_uses], sort_keys=True)


def no_progress(recent, window=3):
    """Exit (4): the last `window` fingerprints are all the same."""
    last = recent[-window:]
    return len(last) == window and len(set(last)) == 1
```

`sort_keys=True` does quiet work here. Without it, the same call with its arguments in another order would look like something new. The project's window is 3: short enough to catch a tight **doom loop**, the same useless action again and again, and long enough to forgive a single repeat.

> **Predict first.** An agent polishes one paragraph. On every turn it calls `edit_file` with a slightly different wording, and it never gets anywhere. The cap is 12, the window is 3, and there is no budget. How does the run end?
>
> - **A.** With `no_progress` on turn 3
> - **B.** With `max_iters` after turn 12
> - **C.** Not at all

<details>
<summary>Check your prediction</summary>

**B.** Each call has a new text in its input, so no two fingerprints are equal, and the detector sees a busy agent. It finds *identical* repetition and no other kind. This is one reason to keep the cap even when you have a clever detector.

</details>

That was a miss. The false alarm is worse, because (4) is the one guard whose simple form stops an agent that is doing everything right. An agent that polls a build or retries a flaky network call makes the same call several times. There are three ways to tell it from a stuck one, cheapest first:

- **Fold the observation into the fingerprint.** Check after the tools have run, and strip times and durations first, or every result looks new. "Running", "running", "passed" is progress, and three identical failures are not.
- **Give polled tools a wider window.** This costs one dictionary lookup, and a real stall on that tool is noticed later.
- **Exempt certain tools by name.** It is blunt, explicit and easy to audit.

The script feeds four scripted traces to three detectors:

![Four scripted traces as rows of turns, a doom loop, a short build poll, a long build and healthy edits, with the turn on which each of three no-progress detectors fires: calls only stops the first three; folding in the observation spares the short poll; a window of 6 for the polled tool stops only the doom loop.](diagrams/04-no-progress.svg)

*Only the doom loop should stop. Every red mark is a run that was stopped by mistake.*

<details>
<summary>Show the script's output</summary>

```text
same call, keys in two orders: sorted equal True, unsorted equal False
trace                    calls only       + observation   + polled window 6
doom loop                    turn 3              turn 3              turn 3
build poll                   turn 3               never               never
long build                   turn 3              turn 3               never
healthy edits                 never               never               never
```

</details>

> **Tip.** Log the fingerprint together with the exit reason. "No progress at iteration 7, signature `[["read_file", {"path": "src/main.py"}]]`" is a diagnosis. "No progress" alone is a riddle, and somebody will have to solve it with the traces of [post 21](hrn-021).

---

## 10. Streaming versus batch turns

So far we waited for the whole response before we acted. That is a **batch** turn. In a **streaming** turn, the harness reads the response while it is being written and can start a tool as soon as its call is complete.

"Complete" has a precise meaning. The arguments of a call arrive in pieces, as `input_json_delta` events with fragments in `partial_json`. You collect the fragments and parse them once the block's `content_block_stop` event arrives (Anthropic, ["Streaming messages"](https://platform.claude.com/docs/en/build-with-claude/streaming), 2026). That buffer is the extra state of a streaming loop, together with a decision: what happens to a call that is half received when the connection drops?

![Batch and streaming schedules of one turn whose response holds two tool calls, on one schematic time axis: batch starts both tools after the last token; streaming starts tool A when its block completes, while call B is still generated, saving the tail after that block.](diagrams/05-batch-vs-streaming.svg)

*The model writes for just as long in both lanes. Streaming only moves the start of a tool forward, to the end of its own block.*

The saving is whatever the response still holds after the first complete call, such as a second call. If the call is the last thing in the response, streaming saves nothing ([post 23](hrn-023)). You also start before `stop_reason` arrives. So do it only with tools that are safe to run for nothing, and never with strict tools, whose calls must wait for `tool_use`.

> **Good to know.** The per-tool flag `eager_input_streaming` delivers the arguments without buffering them on the server. The fragments start sooner, and the price is that they may not add up to valid JSON (["Fine-grained tool streaming"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/fine-grained-tool-streaming), 2026).

Two benefits really belong to streaming. A person sees output at once, and can **interrupt the run in the middle of a turn**, which approvals and steering build on ([post 15](hrn-015)). A third is often credited to it by mistake: *interleaved thinking*, where the model reasons between tool calls. That depends on the thinking configuration. Adaptive thinking includes it, and older models such as Claude Haiku 4.5 need a beta header (Anthropic, [extended thinking reference](https://platform.claude.com/docs/en/build-with-claude/extended-thinking/reference), checked on 23 December 2026).

Start with batch, as the project does. Change to streaming when waiting or interrupting is your problem.

---

## 11. Make it run: four runs, four exits

The project holds `run()` with all four exits in [`loop.py`](codebox), a scripted model and a real adapter in [`models.py`](codebox), and two small tools. Its demo is in [`__main__.py`](codebox), and its seven tests in [`test_loop.py`](codebox) pass without an API key. The calculator walks the syntax tree of the expression instead of calling `eval`, because a tool is a place where things get executed.

[`four_exits.py`](codebox) makes the scripted model run into each exit in turn:

```text
run                               stop_reason  iterations  tokens_used
(1) answers on turn 1               completed           1            5
(2) cap of 5, never answers         max_iters           5            5
(3) budget of 120, 50 a turn           budget           3          150
(4) same call, window of 3        no_progress           3            3
```

Row (3) is the overshoot from Section 7. Three things are left out on purpose: streaming, the `stop_reason` check of Section 4, and the error handling of Section 3.

## Case file: the show that stops at Saturn

This planetarium is invented, and so are its log and its agent. The rules come from this post.

It is two in the afternoon, and the dome opens at eight. An agent is preparing tonight's show: it looks up which planets are visible, writes the narration, and starts the job that renders the film. You look after its harness, which is the simple loop of this post with a cap of 12, a window of 3 and no budget. This morning it ran twice.

- **Run 1** ended as `completed`. The narration consists of one sentence: "Let me look up where Saturn stands tonight." The search tool runs on the provider's side, and the raw response says `pause_turn`.
- **Run 2** ended as `no_progress`. Its last three turns called `render_status` with the same job number. The first two read "12%" and "31%", and the third call never ran.

> **Case question 1.** Why was run 1 reported as completed?
>
> - **A.** The cap of 12 was too low for the search.
> - **B.** The model declared victory without checking its work.
> - **C.** The loop saw no tool call for it to run, and took that for an answer.

<details>
<summary>Check your answer</summary>

**C.** The provider had paused its own search loop and was waiting for us to continue. Our loop asked only whether there was a tool to run, found none, and filed the sentence as the narration. Nothing points to the cap, which would have reported `max_iters`. The model declared nothing at all: it was in the middle of its work.

</details>

> **Case question 2.** You want the render job to finish tonight. You also want the loop to stop early if the job hangs. What is the smallest change that does both?
>
> - **A.** Compare the results as well as the calls, and leave the window at 3.
> - **B.** Switch exit (4) off until the show is over.
> - **C.** Raise the window to 30 for all tools.

<details>
<summary>Check your answer</summary>

**A.** This job reports a percentage, so a healthy job, polled slowly enough, gives a new result each time. If it hangs at 31%, three equal results in a row stop the run, which is what we want. A tool that says only "running" would need a wider window of its own. B and C let the render finish too, and both leave an agent that is really stuck to burn turns until the cap.

</details>

> **Case question 3.** Polling needs more turns, so a colleague raises the cap from 12 to 36. "Three times the turns, three times the cost at worst," they say. "We don't need a budget." Suppose the requests grow as in Section 8. What do you answer?
>
> - **A.** Agreed, because the cap now limits the cost to three times the old one.
> - **B.** A full run sends nearly eight times the input tokens, so add a budget and check it before each call.
> - **C.** Go back to 12, because a higher cap makes the agent less careful.

<details>
<summary>Check your answer</summary>

**B.** Request 36 sends $6{,}000 + 35 \times 3{,}100 = 114{,}500$ tokens. All 36 together send $36 \times (6{,}000 + 114{,}500) / 2 = 2{,}169{,}000$, against 276,600 for twelve. That is 7.8 times as much, and one large result would make it worse still. The higher cap is reasonable, because this task needs the turns. It is just not a limit on the bill.

</details>

<details>
<summary>Close the case</summary>

You make three changes: exit (1) reads `stop_reason` and continues a paused turn, the fingerprint includes the result, and a token budget stands beside the cap of 36. The third run writes a whole narration and waits for the film. At six you have both.

Then you read the narration from beginning to end, before two hundred people hear it. `completed` now means that the model has finished. Whether Saturn is really where the text says is a question for [post 11](hrn-011).

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Taking "no tool call" for "finished", and shipping half a sentence.
2. Sending one message per tool result, or letting a tool's exception end the run.
3. Expecting the model to remember something that was not in the messages.
4. Using `max_iters` as a cost control, or checking the budget after the call.
5. Stopping an agent that waits, because the fingerprint saw the call and not the result.
6. Reading a final answer as a correct one, or hoping that streaming will fix it.

---

## Further reading

- Yao, S. *et al.*, ["ReAct: Synergizing Reasoning and Acting in Language Models"](https://arxiv.org/abs/2210.03629) (ICLR 2023; arXiv, 6 October 2022): the pattern, and the results quoted in Section 1.
- Anthropic, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (19 December 2024): workflows and agents, the simplest solution first, and stopping conditions.
- Anthropic, ["Stop reasons and fallback"](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) (2026): every `stop_reason` value and what to do with it.
- Anthropic, ["Handle tool calls"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) and ["Parallel tool use"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use) (2026): `tool_use_id`, `is_error`, and why results travel together.
- Anthropic, ["Streaming messages"](https://platform.claude.com/docs/en/build-with-claude/streaming) (2026): the events of a stream, with `input_json_delta` and `content_block_stop`.
- Faros AI, ["Harness engineering"](https://www.faros.ai/blog/harness-engineering) (22 May 2026, updated 21 December 2026): victory declaration and context anxiety as failures that a harness can repair.
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): its section on the agent loop collects sources on lifecycle hooks, checkpoints and stop conditions.
- [The economics of context](ctx-005) in *Context Engineering*: prompt caching, which makes a growing history affordable.
- [Write strategies](ctx-008) in *Context Engineering*: scratchpads and plan files, used here as loop state.

## What to read next

- **[Post 04 - Why the harness beats the model: the evidence](hrn-004):** how strong the evidence is that work on the harness moves results more than a new model does.
- **[Post 05 - Agent failure modes: victory declaration, context anxiety, doom loops](hrn-005):** six named ways a loop goes wrong, and the component that repairs each.
