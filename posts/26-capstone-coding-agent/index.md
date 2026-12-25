# 26 - Capstone: a long-running, trusted coding-agent harness

> **TL;DR.** An agent has a list of forty tasks, the list is too long for one context window, and you would like to sleep. In this last post we put the parts of the series together into one small program for that: a driver, an independent check, a memory for mistakes, a meter and a trace. Four parts are missing on purpose, and we say so. Then we give the program some bad nights, and we find that a few of the parts we did build hold less than they promise.

![The component map of post 02 with the capstone placed on it. Seven components are held by a module of the project: 01 loop, 04 context management and 10 long-horizon patterns by driver.py, 03 state and 06 verification by core.py, 05 memory by memory.py, 11 observability by observe.py, with cost.py named on the loop as its budget exit. Four are drawn dashed, because the project does not ship them: 02 tools, 07 hooks, 08 permissions and 09 orchestration.](diagrams/01-capstone-architecture.svg)

*Seven of the eleven components are code in this project. The four dashed ones are open seams: we know where each would be plugged in, and nothing is there yet.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **The window is disposable, and the state is not.** Each attempt starts fresh with three things: its task, the last failure report and the learned rules. Finished work and rules outlive it.
- **"Spec complete" means that each task passed once.** Nobody checks the first task again after the last one. In our test it was broken, and the run reported success.
- **The check runs the agent's code inside the harness.** One line in a generated file ends the driver with exit code 0, and an endless loop holds it for ever.
- **The rules file is written and never read back.** After a restart the agent makes the same mistakes again.
- **The meter counts attempts and not tokens.** The driver books the same fixed sizes, whatever a model has used.
- **Eight green tests noticed three of eight faults** that we planted.
- **An A/B on two tasks proves nothing,** even when one side wins both.

**Have ten minutes?** Read [Section 3](#3-the-long-horizon-driver) for the driver, [Section 5](#5-the-guards-and-the-seam-where-they-belong) for what is missing, and [Section 11](#11-what-to-ship-next) for the order in which to build your own.

</details>

> **Before you start.** The project is for reading and for offline runs. Do not connect it to a real model: its check runs the model's code inside the harness, with your rights and your keys (Section 5). (The outcomes below, and some printed output, call the project "the companion".)
>
> **Prerequisites:** [Post 25 - Build #2: add hooks, sandbox, and sub-agents](hrn-025), the guards; [Post 10 - Continual learning and the ratchet: every mistake becomes a rule](hrn-010), the ratchet; [Post 12 - Planner, generator, evaluator: separating the roles](hrn-012), the three roles; [Post 18 - Long-horizon and multi-context execution: Ralph loops and context bridging](hrn-018), the loop that outgrows one window.
>
> **Safe to skip?** You can skip this post if you can already run a spec to completion across fresh contexts with an independent evaluator, a ratchet and a cost ceiling, and can say exactly what such a build leaves unguarded.
>
> **After reading, you will be able to:**
>
> - Run the capstone's driver on a spec across fresh contexts, and say which of the eleven components each module of the companion holds.
> - Follow one failure from the verifier's report to a learned rule and the attempt that passes, and say why a restart forgets a rule the rules file still holds.
> - Map the companion's three stop reasons onto the four exits, and read from its eight tests what each pins and what it leaves unseen.
> - Run a harness A/B with the model held fixed, read it as resolved rate against cost, and say why a two-task set cannot be called.
> - Price a run from the cost meter with and without its cached prefix, and name the cache writes the driver leaves out.
> - Name every seam the capstone leaves open and where each wires into the driver, describe its deployment shape, and order the work to ship next.

---

## 1. The question: what does the whole series look like as one machine?

Far out on the ocean, an alarm clock rings in the cabin of a small boat. The sailor is alone and has slept for twenty minutes. Head out of the hatch, once round the horizon: no ship. The self-steering gear has held the course. Then a look into the logbook, because a head that has not had a whole night's sleep for two weeks should not be trusted with the level of the water tank. One new line, alarm set, back to the bunk.

Nobody on this boat is ever properly awake, and it crosses the ocean. The arrangement does it: a gear, an alarm, a book, a ration of water.

We want the same for a coding agent. It gets a **spec**, an ordered list of tasks, each with a check that code can decide. It works through the list, longer than one context window lasts, and it either finishes or stops for a reason that has a name. The series began with `Agent = Model + Harness` ([Trivedy, 2026](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness); [post 01](hrn-001)). This is the right-hand side, or most of it, in one program.

### Where the components physically live

Five modules do the work. Here they are, on the map of [post 02](hrn-002):

| Module | What it holds | Component | Posts |
|---|---|---|---|
| [`core.py`](codebox) | the spec, the workspace, the verifier | 03 state, 06 verification | [08](hrn-008), [11](hrn-011) |
| [`driver.py`](codebox) | `plan()` and `build()`: a fresh context for each attempt, the roles, the stop reasons | 01 loop, 04 context management, 10 long-horizon patterns | [03](hrn-003), [12](hrn-012), [18](hrn-018) |
| [`memory.py`](codebox) | the ratchet: a failure becomes a rule that later attempts read | 05 memory | [10](hrn-010) |
| [`observe.py`](codebox) | the trace, one tree for the whole build | 11 observability | [21](hrn-021) |
| [`cost.py`](codebox) | the meter and its ceiling | the budget exit of 01 loop | [19](hrn-019), [23](hrn-023) |

Four components have no module: 02 tools, because the generator returns a dictionary of files and makes no tool calls; 07 hooks and 08 permissions, because there is then no call to stand in front of; and 09 orchestration, because this is one agent.

So the project lacks one of the four conditions of post 02, the tools. By that strict definition it is not even a harness yet. Build #1 had tools and a check, but no context management. None of our three builds has everything, and joining them is left to you.

A scripted function plays the model, so everything runs offline and gives the same result each time. That makes the *arrangement* easy to read. It says nothing about how well a real model would do in it.

---

## 2. The layout

The source has 455 lines in seven files, comments included, and imports only Python's standard library. The driver is the longest file, because the other parts meet there. [`__main__.py`](codebox) is a demo with a spec of two tasks.

<details>
<summary>Show every file with its size</summary>

[`line_count.py`](codebox) reads the project without importing it:

```text
coding-agent/
  src/coding_agent/
    __init__.py           20   the public surface, re-exported
    __main__.py           52   the offline demo
    core.py               80   Workspace, Task, Spec, VerifyResult, the verifier
    driver.py            140   plan() and build(): the long-horizon loop
    memory.py             37   Ratchet: learn(), as_context()
    observe.py            63   Span, Tracer: nested spans, render()
    cost.py               63   CostMeter: prices, cache rates, ceiling
  tests/
    test_coding_agent.py 151   8 tests
source: 455 lines across 7 modules; tests: 151 lines
imports from outside the standard library: none
```

</details>

---

## 3. The long-horizon driver

The engine is a **Ralph loop** ([Huntley, 2025](https://ghuntley.com/ralph/); [post 18](hrn-018)): start with an empty window, do one task from the written spec, keep the result, begin again.

Why throw the window away? For two reasons that are easily confused. As a window fills, the work tends to get worse, which is **context rot**. And some models wrap up early because they *believe* that the window is nearly full, which is **context anxiety** ([post 05](hrn-005)). A window that is new for every attempt gives both little room. The price is that everything worth keeping has to be written down.

What is a "fresh context" here? Exactly three arguments: the task, the last failure report on *this* task, and the learned rules. This is the heart of `build()` in [`driver.py`](codebox):

```python
                for attempt in range(1, max_attempts + 1):
                    # budget is an economic stop condition, checked before spend
                    if cost.over_budget():
                        run_span.set("stop.reason", "budget")
                        return BuildResult(False, completed, commits, ratchet.rules[known:],
                                           replace(cost), "budget", task.name,
                                           run_span if tracer else None)

                    with _maybe_span(tracer, "attempt", index=attempt) as att:
                        with _maybe_span(tracer, "generate"):
                            # booked before the call: one that fails may cost as well
                            cost.add(input_tokens=in_tok, cached_tokens=cached_tok,
                                     output_tokens=out_tok, seconds=seconds_per_attempt)
                            files = generator(task, feedback, ratchet.as_context())
                            workspace.files.update(files)

                        with _maybe_span(tracer, "evaluate") as ev:
                            verdict = task.verify(workspace)
                            ev.set("ok", verdict.ok)

                        if verdict.ok:
                            att.set("outcome", "pass")
                            commits.append(Commit(task.name, workspace.snapshot()))
                            completed.append(task.name)
                            passed = True
                            break

                        att.set("outcome", "fail")
                        feedback = verdict.report
                        if attempt >= learn_after:
                            ratchet.learn(rule_from(task, verdict.report))
```

Do not copy this into anything live. Several of its lines have faults, and we will come to them.

Around it runs a second loop, over the tasks of the spec. It sets `feedback = None` at the start of each one. So a report stays with its task, and a rule goes everywhere.

<details>
<summary>Show the whole function (the same warning holds)</summary>

```python
def build(spec: Spec, generator: Generator, *,
          workspace: Optional[Workspace] = None,
          ratchet: Optional[Ratchet] = None,
          cost: Optional[CostMeter] = None,
          tracer: Optional[Tracer] = None,
          max_attempts: int = 3,
          learn_after: int = 1,
          rule_from: Callable[[Task, str], str] = _default_rule,
          tokens_per_attempt: tuple = (500, 1500, 300),  # (fresh, cached, output)
          seconds_per_attempt: float = 1.5) -> BuildResult:
    if not spec.tasks or max_attempts < 1:
        raise ValueError("a build needs a task and an attempt")
    workspace = workspace if workspace is not None else Workspace()
    ratchet = ratchet if ratchet is not None else Ratchet()
    cost = cost if cost is not None else CostMeter()
    known = len(ratchet.rules)                          # older rules are not this run's
    commits: List[Commit] = []
    completed: List[str] = []
    in_tok, cached_tok, out_tok = tokens_per_attempt

    with _maybe_span(tracer, "build.run", spec_tasks=len(spec.tasks)) as run_span:
        for task in plan(spec):
            with _maybe_span(tracer, "task", task=task.name) as task_span:
                feedback: Optional[str] = None
                passed = False

                for attempt in range(1, max_attempts + 1):
                    ...                              # the block above

                task_span.set("passed", passed)
                if not passed:
                    run_span.set("stop.reason", "task_failed")
                    return BuildResult(False, completed, commits, ratchet.rules[known:],
                                       replace(cost), "task_failed", task.name,
                                       run_span if tracer else None)

        run_span.set("stop.reason", "spec_complete")
    return BuildResult(True, completed, commits, ratchet.rules[known:], replace(cost),
                       "spec_complete", None, run_span if tracer else None)
```

</details>

The demo asks for two functions, `add` and `is_even`. The scripted model gets `add` wrong until a rule about it is in front of it. [`spec_run.py`](codebox) prints what each call was handed:

```text
  call 1: task add      handed no report, 0 rule(s); wrote calc.py; verdict fail; commits 0
  call 2: task add      handed last report, 1 rule(s); wrote calc.py; verdict pass; commits 1
  call 3: task is_even  handed no report, 1 rule(s); wrote parity.py; verdict pass; commits 2
```

![Three generator calls left to right, each a fresh context showing what the driver handed it: call 1 on task add with no report and 0 rules, verdict fail in red; call 2 on add with the last report and 1 rule, verdict pass; call 3 on is_even with no report and 1 rule, verdict pass. Below, the state after each call: the ratchet holds 1 rule after each call, commits rise 0, 1, 2, and the cost meter reads 0.00415, 0.00830 and 0.01245 dollars.](diagrams/02-multi-context-run.svg)

*Three short contexts, one build. The report stays with its task. The rule, the commits and the meter go on.*

A "commit" here is a copy of the workspace, which is a dictionary in memory. Nothing in the project rolls back.

> **Predict first.** We change the script. In the second task, the model writes a correct `is_even`, and in passing it also replaces `calc.py` with the old, wrong `add`. What does the driver report?
>
> - **A.** `task_failed`, because the check of `add` fails now.
> - **B.** `spec_complete`, with only `is_even` completed.
> - **C.** `spec_complete`, with both tasks completed.

<details>
<summary>Check your prediction</summary>

**C.** Each task is checked once, on its turn. After that nobody looks at it again. The last commit contains a broken `add`, and the report lists it as completed.

</details>

[`awkward_runs.py`](codebox) does this and prints both sides:

```text
  task 2 also overwrites the file of task 1    spec_complete; completed ['add', 'is_even']
    the check of task 1, on the last commit    ok=False: add(2, 3) == -1, expected 5
```

![Two commits side by side. After task 1, commit 1 holds calc.py with a correct add, and the check of add passes. After task 2, commit 2 holds a correct parity.py and a calc.py overwritten with the wrong add; the check of is_even passes, and the check of add was not run. Run now, it fails with add(2, 3) == -1, expected 5. Below, the driver's report: spec_complete, completed add and is_even.](diagrams/04-checked-once.svg)

*The pass of task 1 describes commit 1. The report uses it for commit 2.*

The repair is an old custom of software teams: before each commit, run the checks of *all* finished tasks. A rejected attempt leaves traces too. Its files stay in the workspace, and the next successful commit takes them along. Put back the last good snapshot before you try again.

### What actually stops it

Every loop of this series has four exits ([post 03](hrn-003)). How many does this one have?

| Stop reason | What fires it | The exit |
|---|---|---|
| `spec_complete` | every task has passed its check, once | (1), `completed` |
| `task_failed` | one task has used up its `max_attempts` | (2), `max_iters`, but counted per task |
| `budget` | the ceiling has been reached when an attempt is about to start | (3), `budget` |
| none | nothing; it is not implemented | (4), `no_progress` |

Two rows need a second look. The cap in row two starts again with each task. A spec of fifty tasks with three attempts each may run $50 \times 3 = 150$ attempts, and only the budget limits the whole. If you pass no meter, `build()` makes one without a ceiling.

And there is no exit (4), the one that ends a **doom loop**. A model that hands in the same wrong file three times uses up all three attempts, and the driver does not notice the repetition. Comparing each candidate with the one before it would save the third.

At `task_failed` the whole build stops, even if the other tasks have nothing to do with this one. It does hand back its commits. But a second call to `build()` starts at task 1 again, so to go on, *you* have to pass it the last commit and the rest of the list. An exception is worse. If the model call fails in task 2, `build()` ends without a result, and the list of commits is gone.

---

## 4. Planner, generator, evaluator

The three roles of [post 12](hrn-012) are not a module. They are the order in which the driver calls things. The **generator** proposes files, and an independent **evaluator** judges them, here the task's own check. The generator's opinion of its work is never asked for, so a cheerful "done" counts for nothing. That was the victory declaration of post 05.

And the **planner**? This is all of it:

```python
def plan(spec: Spec) -> List[Task]:
    """The planner. Here it preserves order; a real planner would decompose and
    sequence. Separated out so the role is explicit (Post 12)."""
    return list(spec.tasks)
```

It copies the list. A person has planned here, by writing the spec. That is a sensible place to begin, because nothing in this program could check a planner: a bad list of tasks can pass every one of its own checks.

The evaluator has more to say. [`core.py`](codebox) builds it from pairs of arguments and expected results. (Do not copy this one either, for the reason in Section 5.)

```python
        ns: dict = {}
        try:
            # dont_inherit: the __future__ import of this module must not reach the file
            exec(compile(source, path, "exec", dont_inherit=True), ns)
        except Exception as exc:
            error = "".join(traceback.format_exception_only(exc)).strip()
            return VerifyResult(False, f"{path} import error: {error}")
        fn = ns.get(fn_name)
        if not callable(fn):
            return VerifyResult(False, f"no callable {fn_name!r} in {path}")
        for args, expected in cases:
            try:
                given, want = copy.deepcopy((args, expected))   # an attempt must not change the cases
                if (got := fn(*given)) != want:
                    return VerifyResult(False, f"{fn_name}{args!r} == {got!r}, expected {expected!r}")
            except Exception as exc:
                return VerifyResult(False, f"{fn_name}{args!r} raised {type(exc).__name__}")
        return VerifyResult(True)
```

With the test for a missing file, just above this block, there are five ways to fail, and each has a sentence of its own. That matters twice here. In the demo, `add(2, 3) == -1, expected 5` goes back to the generator as the report. The same text then becomes the rule. A check that only says "wrong" would leave you with a rule that says "wrong".

The check sees one file at a time. If a later `total.py` imports `calc.py`, the report calls that module missing, because the workspace is a dictionary and not a folder.

> **Good to know.** The last comparison asks the *result* whether it differs from 5. In `awkward_runs.py`, a generated `add` returns a number that claims to be equal to everything, and it passes. Nobody writes that by accident. But a check that runs the agent's code also runs the agent's idea of what "equal" means.

---

## 5. The guards, and the seam where they belong

[Post 25](hrn-025) built a deterministic hook, a sandbox and an approval gate. **This project ships none of them.** Here is where each would go in `build()`:

| Guard | Where it belongs | What it is for | From |
|---|---|---|---|
| hook | before `workspace.files.update(files)` | a file that this task has no business writing | [post 13](hrn-013) |
| sandbox | around `task.verify(workspace)` | the agent's code, while the check runs it | [post 14](hrn-014) |
| approval gate | before `commits.append(...)` | work that a person has to see first | [post 15](hrn-015) |

The middle row is the urgent one. `exec` runs the generated file inside the driver's own process, with the driver's rights. As with the gate of [post 24](hrn-024), its `except Exception` sounds safer than it is:

```text
  the generated file calls sys.exit(0)         SystemExit with code 0, no BuildResult
  the generated file never ends                still running after 3 s; we killed it
```

In the first case the whole program ends, and it tells the operating system that all went well. In the second no exit helps, because the driver looks at its exits only *between* attempts. And while such a file runs, it can read whatever the driver can read, keys included. Today that is harmless only because the "model" is a few fixed lines.

> **Watch out.** Build #2's sandbox does not repair this. It checks the text of shell commands, and `exec` is not a shell command. The check has to move into a process of its own, with a time limit, inside a container or a stricter box, without your keys. The driver then reads the verdict from outside. An exit code of 0 is not a verdict ([post 18](hrn-018)).

### What the guards buy you

Would all three together make it safe to leave the agent alone? No. They lower the damage. Post 25 got past its own sandbox in several ways, its approval gate says yes to everything unless you give it a decider, and the whole is no security boundary. The sailor wears a lifejacket. It is not the reason for going to sleep.

---

## 6. Memory and the ratchet

The logbook of this harness is the **ratchet** of [post 10](hrn-010): each mistake becomes a rule. After a failed attempt the driver makes a rule from the report, here `[add] previously failed: add(2, 3) == -1, expected 5`. Every later attempt reads it, in every task. This is how a rule gets into the book, from [`memory.py`](codebox):

```python
    def learn(self, rule: str) -> bool:
        """Record a rule if it is new. Returns True if it was added."""
        rule = " ".join(rule.splitlines())  # one line in the file is one rule
        if rule in self.rules:
            return False
        self.rules.append(rule)
        if self.path is not None:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(rule + "\n")
        return True
```

Post 10 gave the ratchet three teeth: a line that the model reads, a hook that enforces it, and a check by a reviewer. Only the first is here. A line in a prompt is a request. The model may follow it or not.

The class is also less choosy than a person would be. It keeps a rule after *every* failure, and two reports that differ in one number become two rules. It never throws one away. Fifty tasks with one failure each (an illustrative number) leave the last task with fifty rules to read, most of them about work that is finished. Drop a rule when its task is committed, unless a person finds that it holds for other tasks too.

> **Tip.** Put the rules *behind* the spec in your prompt. For a prompt cache, a change loses what stands behind it ([post 09](hrn-009)). The spec stays the same all night, and the rules grow. The project leaves the order to the generator, which gets the rules as a separate argument.

### What the rules file survives

If you give the ratchet a path, it writes each rule to a file. That looks like a memory that survives a restart. Part 2 of [`spec_run.py`](codebox) runs the demo three times on one file, as three processes would:

```text
Part 2: one rules file, three processes
  first process               rules at start 0; failed attempts 1; lines in the file 1 (1 distinct)
  restart, Ratchet(path=...)  rules at start 0; failed attempts 1; lines in the file 2 (1 distinct)
  restart, rules read back    rules at start 1; failed attempts 0; lines in the file 2 (1 distinct)
```

The second process makes the old mistake again and writes the old rule a second time. Look at `learn()`: the file is only ever opened with `"a"`, for appending. No line in the project reads it. And "is this rule new?" is asked of the list in memory, which is empty after a restart.

In the third row the *caller* has read the file, removed the duplicates and handed over the rules. A logbook helps only a sailor who opens it after waking up.

---

## 7. Observability and harness A/B

With a tracer, the run leaves a tree ([post 21](hrn-021)): the build, its tasks, their attempts, and in each attempt one `generate` and one `evaluate`.

<details>
<summary>Show the rest of the script's output, with the tree</summary>

```text
rules learned: ['[add] previously failed: add(2, 3) == -1, expected 5']
commits: ['add', 'is_even']; files in the last commit: ['calc.py', 'parity.py']
cost: $0.0124: 1500 fresh in, 4500 read from the cache, 0 stored, 900 out, 4.5 s
stop reason: spec_complete -> exit (1), completed

build.run  [spec_tasks=2 stop.reason=spec_complete]
  task  [task=add passed=True]
    attempt  [index=1 outcome=fail]
      generate
      evaluate  [ok=False]
    attempt  [index=2 outcome=pass]
      generate
      evaluate  [ok=True]
  task  [task=is_even passed=True]
    attempt  [index=1 outcome=pass]
      generate
      evaluate  [ok=True]
```

</details>

For a build of fifty tasks you would search it for `outcome=fail` and open only those branches. The tree does not contain the report, so you learn *where* it failed and not *why*. It also lives in memory and has no times. Write it to a file while the run is going on, as post 21 does.

### Running the A/B

Does the ratchet earn its place? The method is that of [post 22](hrn-022): keep the model and the tasks fixed, change one thing in the harness, and compare task by task. [`ab_demo.py`](codebox) runs the demo's spec with learning on, and again with `learn_after=99`, a threshold that is never reached. Both runs may make three attempts per task.

> **Predict first.** With learning on, the run needs three attempts for the two tasks and costs $0.0124. What does the run without learning cost?
>
> - **A.** Less, because it stops at the first task.
> - **B.** The same.
> - **C.** Twice as much, because both tasks use up their attempts.

<details>
<summary>Check your prediction</summary>

**B.** It hands in the same wrong `add` three times, and the cap ends the build. Three attempts, $0.0124, nothing finished. It never gets to `is_even`. Seen on the bill alone, the two harnesses are twins.

</details>

```text
  learn_after=1 (ratchet on)    resolved 2 of 2; spec_complete; completed ['add', 'is_even']; spend $0.0124; per completed task $0.0062; repeated candidates 0
  learn_after=99 (ratchet off)  resolved 0 of 2; task_failed; completed []; spend $0.0124; per completed task none completed; repeated candidates 2
```

Two to nothing, at the same price. It looks like a triumph, and it proves nothing, for three reasons:

- **Two tasks are too few.** If both versions were equally good, a fair coin would still give two wins out of two to one side half of the time: $p = 2 \times (1/2)^2 = 0.50$. That is the **sign test** of post 22. Even a clean sweep needs six tasks to fall below 0.05.
- **They are not even two.** `is_even` was lost because `add` had failed before it and the driver stopped.
- **The result was built in.** Our script obeys any rule about its task and ignores the report. A real model reads the report and might repair `add` without any rule.

Do not reach for the interval of post 22 here. Both differences are exactly 1, so their spread is 0, and the 95% interval shrinks to a single point. It looks like certainty, and it comes from having two numbers. Post 22 needed about 312 tasks, with three runs each, to find a gain of 5.4 points four times out of five.

<details>
<summary>Show the rest of the script's output</summary>

```text
the model is held fixed; only learn_after moves
per task, resolved (on/off): add 1/0, is_even 1/0 (never attempted when off)
discordant pairs 2: 2 for the ratchet, 0 against; sign test p = 0.50: not callable
the fewest discordant pairs, all one way, that reach p < 0.05: 6
```

A **discordant pair** is a task that one version solved and the other did not. This is the loop that runs both versions:

```python
    for learn_after in (1, 99):                    # the ratchet on, then off
        cost, seen = CostMeter(budget_usd=1.00), {}
        res = build(mkspec(), watch(generator, seen), workspace=Workspace(), ratchet=Ratchet(),
                    cost=cost, learn_after=learn_after, max_attempts=3)
        repeats = sum(a == b for c in seen.values() for a, b in zip(c, c[1:]))
        results[learn_after] = (res, cost, repeats)
```

</details>

For evidence with a real model, look elsewhere. LangChain moved its agent from 52.8% to 66.5%, a gain of 13.7 points, on [Terminal-Bench 2.0](https://www.tbench.ai/) with the model kept at `gpt-5.2-codex` ([Trivedy, 2026](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering)). In our grades that is *firm*, with the doubts about its reasoning settings that [post 04](hrn-004) lists.

![A four-stage cycle of cards: the harness run emits a trace; the trace localises a failure to attempt 1 of add, at evaluate, ok=False; an A/B with the model held fixed decides whether a change helps, here 2 of 2 resolved against 0 of 2 at the same 0.0124 dollars, p = 0.50, not callable; the fix is kept as a rule, which the project does, and as a task in a fixed set, which is left to you; and the changed harness runs again.](diagrams/03-eval-observability-loop.svg)

*The trace finds the place, the A/B decides, the ratchet keeps the fix. The project does the first and half of the last. The fixed set of tasks is yours to build.*

---

## 8. Cost guardrails

Water is rationed on the boat, and tokens in the harness. The **meter** in [`cost.py`](codebox) adds up tokens, turns them into dollars and compares the sum with a ceiling.

Its default prices are those of Claude Sonnet 5.6: 2 dollars per million input tokens, 10 for output, a twentieth of the input price for what is read from the cache, and 1.25 times the input price for storing it there for five minutes ([Pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked on 25 December 2026). Put in the prices of your own model.

[`cost_table.py`](codebox) takes the demo's 1.2 cents apart. With 4,500 of its 6,000 input tokens from the cache, the run costs $0.0124, and without a cache $(6{,}000 \times 2 + 900 \times 10) / 10^6 = \$0.0210$, or 1.69 times as much. The more a run reads, the wider that gap: 2.33 times for the longest one in the script. The output is 13% of the tokens and 72% of the money, so an answer without padding saves more than it seems to.

<details>
<summary>Show the script's output</summary>

```text
the demo, as the driver books it: $0.0124 for 1500 fresh in, 4500 read from the cache, 900 out
cached share of input: 75%; output: 13% of the tokens, $0.0090 = 72% of the money

run shape (3 attempts)          input : output       75% cached   no cache   penalty
  the demo, generation-heavy     6,000 : 900    ( 6.7 to 1)   $0.0124     $0.0210    1.69x
  a context-heavy task          12,000 : 1,200  (10.0 to 1)   $0.0189     $0.0360    1.90x
  a long-horizon re-read        24,000 : 1,200  (20.0 to 1)   $0.0258     $0.0600    2.33x
```

All token counts here are illustrative. The demo's are the defaults of `build()`.

</details>

> **Find the mistake.** "We went live with `CostMeter(budget_usd=2.00)`," says a colleague. "The agent writes long files now, but we are safe. The run stopped on `budget`, and the meter showed $2.00." Look at the call of `cost.add` in Section 3. What is wrong?

<details>
<summary>Show the mistake</summary>

**The meter never saw the long files.** `in_tok`, `cached_tok` and `out_tok` come from the parameter `tokens_per_attempt`, by default 500 fresh, 1,500 cached and 300 out. The driver books them for every attempt, whatever the model has used. The run stopped after 482 attempts, and the real bill can be any size. This is an attempt counter with a dollar sign. Feed the meter with the usage figures from the provider's answers. There, as in the meter, `input_tokens` leaves out what was read from the cache or stored in it.

</details>

Suppose that you do. Then a second gap closes as well, and a third one stays.

**The driver leaves out the storing.** A text has to be stored before it can be read. The meter has a price for that, but the driver books every attempt as a cache read, even the *first*. The script puts the writes back:

```text
what the driver leaves out: storing the prefix (the demo's attempts, for five minutes)
  as the driver books it: every attempt reads               $0.0124  (-41% against no cache, $0.0210)
  one write, then reads within five minutes                 $0.0160  (-24% against no cache, $0.0210)
  a write every attempt, each more than five minutes apart  $0.0232  (+11% against no cache, $0.0210)
```

In the last row each attempt starts so late that the stored text has expired. The prefix then costs 25% more than without a cache, as in [post 18](hrn-018), and the whole attempt 11% more. An attempt is a single call here. A real one makes many, and usually only the first of them comes too late.

**The ceiling is checked after the money is spent.** `over_budget()` asks whether the ceiling *has been* reached, so the attempt that crosses it still runs. The overshoot is at most one attempt. If you need a ceiling that holds, reserve the next attempt before you start it ([post 19](hrn-019)).

---

## 9. The tests

Eight tests, 151 lines, no network. Each is about one promise:

<details>
<summary>Show the eight tests, and what each leaves open</summary>

| Test | What it pins down | What it leaves open |
|---|---|---|
| `test_build_completes_a_passing_spec` | one task, one commit, `spec_complete` | whether earlier tasks still pass at the end |
| `test_ratchet_learns_from_failure_then_the_fix_lands` | a failure leaves a rule, the run succeeds, and a later run without a failure reports no new rule | how many attempts it took: the comment says two, and no line checks it |
| `test_unfixable_task_stops_the_build` | exit (2), also for five wrong files that try to look right; an empty spec or an empty check is refused | what a caller would need to go on |
| `test_budget_ceiling_stops_the_run` | exit (3) fires before an attempt, and a call that fails is booked | the attempt that overshoots |
| `test_ratchet_is_append_only_and_dedupes` | the same rule is not added twice, and each rule is one line | nearly equal rules, and the file |
| `test_cost_meter_prices_and_discounts_cache` | the sum for fresh, read, stored and output tokens; negative numbers are refused | where the tokens come from |
| `test_trace_tree_has_the_expected_shape` | the number of spans, the stop reason on the root, a tree for each build | the other values in the tree |
| `test_commits_snapshot_growing_workspace` | the second commit holds the files of both tasks | whether the first commit stays as it was |

</details>

> **Predict first.** We damage a copy of the project. The trace now records every verdict the wrong way round, `ok=True` for a failure and `ok=False` for a pass. How many of the eight tests fail?
>
> - **A.** None
> - **B.** One, the test of the trace
> - **C.** Every test in which a check runs

<details>
<summary>Check your prediction</summary>

**A.** The test counts the `evaluate` spans and does not read them. One span is there, so all is well. Build #2 had the same blind spot, and there a sandbox refusal was filed as `ok`.

</details>

We did this with eight faults, one at a time:

```text
  no budget check                              caught by test_budget_ceiling_stops_the_run
  a commit holds only its own task's files     caught by test_commits_snapshot_growing_workspace
  the same rule is stored twice                caught by test_ratchet_is_append_only_and_dedupes
  the trace records ok the wrong way round     all eight tests pass
  a rule arrives one attempt late              all eight tests pass
  the report never reaches the generator       all eight tests pass
  the report says only 'wrong'                 all eight tests pass
  all commits share one dictionary             all eight tests pass
  caught: 3 of 8
```

We chose the faults ourselves, so 3 of 8 is no measure of quality. But look at which ones got through. Three of them damage the wire that this whole build is about, from the check back to the model, and the suite stays green.

### What the suite structurally cannot see

One generator in the tests raises an error, and the others return harmless text. None hangs, exits, or writes a file that it should not. So the suite says nothing about Section 5, and it cannot: it never asks.

> **Tip.** Plant a fault on purpose now and then. If no test turns red, you have found your next test.

---

## 10. Deployment shape

The boat has to leave the harbour some time. In production three questions get new answers: where things are kept, what starts a run, and where the person stands.

| | In the project | In production |
|---|---|---|
| the spec | an object, built in [`__main__.py`](codebox) | a file with a history, which the agent cannot write to |
| the workspace | a dictionary | a branch in a clone of its own ([post 17](hrn-017)) |
| the rules | a list, and a file that nobody reads | a file that is read at the start and changed by review |
| the result | returned at the end, or lost with an exception | written down after each task |

**The spec** needs protection, because an agent that cannot meet a criterion may change it. Anthropic's harness for long runs only *asks*: agents are to edit the list of over 200 features "only by changing the status of a passes field" ([Young, 2025](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)). A lock is stronger (post 18).

**The clone** matters when you add a rollback. Going back to the last good commit also throws away whatever was not committed, and in a shared folder that may be a colleague's afternoon ([post 08](hrn-008)).

### What starts a run, and where the person sits

A trigger that only calls `build()` throws away what earlier runs have done. Let it hand over a *position*: the spec, the branch, the rules, the finished tasks and the last stop reason ([post 19](hrn-019)). Then a stop is a handoff.

Around it you need an address, behind a login, that takes a spec and returns a run's number, one that reports its state, and a stream of spans to your trace store.

The natural place for the person is the **pull request** (PR). The agent works on its branch and opens a PR, and a person decides whether it is merged. Nobody has to be awake when the agent finishes, and your team knows the form already.

### Does this shape actually ship

Two providers have described systems of their own. Both accounts are *reported*, by our grades.

Anthropic's harness, just quoted, has an **initialiser agent** for the first session, which writes the feature list, a start script and a progress file. A **coding agent** then does one feature per session and commits it "with descriptive commit messages". That is our driver with the preparation taken out, and it is worth copying. Its successor dropped the resets, though, because newer models could work through one long session ([Rajasekaran, 2026](https://www.anthropic.com/engineering/harness-design-long-running-apps)). So test whether *your* model needs a fresh window for every task.

OpenAI built an internal product of about a million lines in five months, none of them written by hand, with roughly 1,500 merged PRs ([Lopopolo, 2026](https://openai.com/index/harness-engineering/); [InfoQ's summary](https://www.infoq.com/news/2026/02/openai-harness-engineering-codex)). There, people *may* review a PR and do not have to, and agents often merge their own. OpenAI adds that this "should not be assumed to generalize without similar investment". Rajasekaran sets one run of the harness beside one run of a single agent, which is an example and no measurement. So these accounts show that such harnesses are in use, and not what the harness contributes.

You can run all this on your own machines or rent it as **Harness-as-a-Service** (HaaS), [Trivedy's name](https://www.vtrivedy.com/posts/claude-code-sdk-haas-harness-as-a-service) for a running agent that you buy. [Post 23](hrn-023) has the sums.

---

## 11. What to ship next

To make this project live, repair it in five places first. The check moves out of the driver's process, into a box with a clock. The meter gets the real usage. Finished work and rules are saved after each task and read at the start. The files of a rejected attempt are put back. And before every commit, all finished checks run again. The project [night-shift](hrn-p01) makes these repairs, except for the box. Only then replace the script with a model, inside the same box. If you use the loop of [post 24](hrn-024), its shell belongs in there too. Send the work into a PR.

### The order to build it in

If you put ten new parts together and the result does nothing, you have ten suspects. This order lets you test each step before the next one leans on it. Use a scripted model up to step 5:

1. **The loop, with a hard cap.** First of all, it has to end ([post 03](hrn-003)).
2. **The check.** From now on, "done" means "checked" ([post 11](hrn-011)).
3. **The other exits,** budget and no progress. Now every stop has a name ([post 19](hrn-019)).
4. **The trace.** All that follows is easier to repair with it ([post 21](hrn-021)).
5. **The guards.** The box first, then hook and approval (posts [14](hrn-014), [13](hrn-013) and [15](hrn-015)). Now you can try a real model on short runs, inside the box.
6. **State that lasts, and the reset.** Now a run is worth resuming ([post 08](hrn-008), [post 18](hrn-018)).
7. **The ratchet, with its file read back.** By now you have failures worth learning from ([post 10](hrn-010)).
8. **Evaluation and A/B.** It measures everything above, so it comes last ([post 22](hrn-022)).

One rule stands behind the list: **you should be able to observe a part before you rely on it.** It is our experience and not a measurement. If your agent runs for five minutes while you watch, you may never need steps 6 to 8.

---

## 12. What this build teaches, and what it cannot do

It teaches one thing in three ways. A job longer than a window can be finished, if the state lasts and the window does not. A failure is worth something, if its report says what was wrong. And a part does what its code does, whatever its name promises: `completed`, `budget` and `rules.txt` have all shown us that.

What you can build now, with the repairs of Section 11, is a harness that works through a written list, stops for a reason you can name, and leaves a record. What is still missing from this one:

- **Guards and tools,** from Section 5.
- **Exit (4),** a check of finished tasks, and a way round a failed one.
- **A memory that reloads and forgets.**
- **Sub-agents.** Build #2 has a `delegate` tool. This build does without it, because every attempt has a fresh window anyway ([post 16](hrn-016)).
- **A judge.** Where no code can decide, a second model can grade the work. It brings habits along. In one study GPT-4 stuck to its verdict in 65% of the cases when two very similar answers changed places, and two of three judges fell for padded lists in 91% of 23 cases ([Zheng et al., 2023](https://arxiv.org/abs/2306.05685)). The authors could not settle whether a judge prefers its own answers. Its standard may also drift, which that paper does not measure ([post 12](hrn-012)).
- **Room for many users.** One spec, one workspace, one budget.

### What still needs a person

Some of it does, however many parts you add. Somebody has to decide what is worth building and what "done" means. Somebody has to look at the work before others depend on it, notice that a check asks the wrong question, and answer for the result. A harness makes these jobs smaller. It does not take them over.

Twenty days out, land comes into sight. The sailor has not slept through one night, has lost the course twice, and found both places in the logbook. That is about what you can ask of an arrangement. A person still chose the harbour, checked the boat before casting off, and looked at the horizon each time the alarm rang.

---

## 13. Make it run

The [code panel](codebox) holds the project and five scripts. None calls a model or needs a key. Begin with [`spec_run.py`](codebox) and find the line in which the report is gone and the rule is still there. Then read [`awkward_runs.py`](codebox).

<details>
<summary>Show the rest of its first part</summary>

```text
  a rejected attempt also wrote draft.py       spec_complete; in the commit ['calc.py', 'draft.py']
  add() returns a number equal to everything   spec_complete
  the model call fails in task 2               ConnectionError, no BuildResult
  a ceiling of $2.00, on 1,000 tasks           budget after 482 attempts, $2.0003
  two tasks, build() called twice              4 generator calls
```

</details>

## Case file: the waltz that tore at bar twelve

This workshop is invented, and so are its tunes and its numbers. The rules come from this post.

Some barrel organs play from a book: a long strip of cardboard, folded like a concertina, with a hole for every note. You run a workshop that punches such books. At night, a harness built from this post works through a list of 40 tunes, with a real model, and with its checks in a container without a network.

For each tune the agent writes a small file that turns the melody into holes. All these files use a shared one, `layout.py`, which says how much cardboard one beat takes: 24 mm. The check measures the result. There must be at least 5 mm between two holes of the same pipe, or the cardboard tears, and no book may be longer than nine metres.

On Monday morning the report says `spec_complete`, 40 of 40. You punch the first eight books from the last commit. On the organ, all eight run a third too fast. The waltz, tune 7, tears at bar twelve, between two holes that are 4.5 mm apart.

In the commits you find the reason. Tune 31 is a long march and would have needed ten and a half metres. So the agent changed `layout.py` from 24 mm to 18.

> **Case question 1.** What do you do before the next book is punched?
>
> - **A.** Go back to the commit made after tune 30, and punch the tunes 1 to 30 from there.
> - **B.** Put the 24 back into `layout.py`, run all 40 checks again, and punch what passes.
> - **C.** Put the 24 back into `layout.py`, and go on punching.

<details>
<summary>Check your answer</summary>

**B.** It takes seconds, and it tells you which tunes pass *now*, all with the same layout. Each check has run only once, so the 40 passes belong to 40 different moments. A is probably fine for its 30 tunes, and "probably" costs cardboard: another shared file may have changed at tune 12. C makes the march too long again, and tunes 32 to 40 have only ever been checked with 18 mm.

</details>

> **Case question 2.** What keeps this from happening again tonight?
>
> - **A.** A rule in the rules file: "Never change `layout.py`."
> - **B.** Ten attempts instead of three, so that the agent finds a better way.
> - **C.** Code that refuses any file except the tune's own, and all finished checks once more before each commit.

<details>
<summary>Check your answer</summary>

**C.** The first half stands before `workspace.files.update(files)`, where a hook belongs. The second half finds the damage that you did not think of. A is a request, and in this project it would be forgotten after the next restart as well. B gives an agent with a bad idea more chances to have it.

</details>

The second night has a new list of 40. In the morning, the run has stopped at ten past ten with `task_failed`. Tune 3, a polka, has a trill whose holes cannot be 5 mm apart at any price. The other 37 tunes were never tried, and the fair is on Saturday.

> **Case question 3.** What do you change in the driver?
>
> - **A.** Put back the files of the last commit, note the polka for the morning, and go on with tune 4.
> - **B.** Let the agent use 4 mm for trills.
> - **C.** Give the polka thirty attempts instead of three.

<details>
<summary>Check your answer</summary>

**A.** No tune needs another one, so one failure need not stop the rest. Put the files back first, because the rejected polka is still in the workspace. B lets the agent decide what cardboard can bear. C pays for thirty tries at something that cannot be done, and the other tunes still wait.

</details>

<details>
<summary>Close the case</summary>

With 24 mm, two tunes turn red: the march, and tune 36, which is nearly as long. You split both into two books and run all the checks once more. A new check asks for the 24 mm as well, because none had ever asked about the speed. From now on the agent can write only the file of its own tune.

The polka waits for you, because no check can say what a trill may lose and still be a trill. You take out every second note and play it to your oldest customer, who asks what has changed. On Saturday the organ has more new tunes than the fair has hours, and somebody has listened to a sample of them. It plays, as always, slightly too loud.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Reading "complete" as "everything works now", when each task was checked once.
2. Running the agent's code inside the harness, or leaving the harness alone because it has guards.
3. A memory file that nobody reads back, or that never loses a line.
4. A budget that counts fixed sizes, leaves out the cache writes, and looks only after the money is spent.
5. Taking a cap on attempts for a detector of repetition.
6. Calling a winner after two tasks.
7. Building all the parts at once.

---

## Further reading

- Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 26 November 2025), and Prithvi Rajasekaran, ["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, 24 March 2026): the feature list and the resets, and the successor that dropped them.
- Ryan Lopopolo, ["Harness engineering: leveraging Codex in an agent-first world"](https://openai.com/index/harness-engineering/) (OpenAI, 11 February 2026), with [InfoQ's summary](https://www.infoq.com/news/2026/02/openai-harness-engineering-codex) (21 February 2026): a million lines, reported.
- Vivek Trivedy, ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain, 10 March 2026) and ["Improving Deep Agents with harness engineering"](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) (17 February 2026): the equation of this series, and a comparison with a fixed model.
- Vivek Trivedy, ["The Claude Code SDK and the Birth of HaaS (Harness as a Service)"](https://www.vtrivedy.com/posts/claude-code-sdk-haas-harness-as-a-service) (23 September 2025): where the name comes from.
- Geoffrey Huntley, ["Ralph Wiggum as a 'software engineer'"](https://ghuntley.com/ralph/) (14 July 2025): the plain loop that our driver tidies up.
- Anthropic, ["Prompt caching"](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and ["Pricing"](https://platform.claude.com/docs/en/about-claude/pricing) (checked on 25 December 2026): the prices of reading and writing, and the lifetimes.
- L. Zheng et al., ["Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena"](https://arxiv.org/abs/2306.05685) (NeurIPS 2023): the habits of a judge.
- [The economics of context](ctx-005) in *Context Engineering*: the stable prefix of a single call.

## What to read next

This is the end of the series, so both ways on lead back into it. For the box around the agent, seen from the attacker's side, go to [sandboxing and permissions](sec-022) in *AI Security*.

- **[Post 02 - The anatomy of a harness](hrn-002):** read the map once more, and mark which of the eleven parts your own agent has.
- **[Post 14 - Permissions, sandboxes, and security: the AI control plane](hrn-014):** before you connect any of these builds to a real model.
