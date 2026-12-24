# 05 - Agent failure modes: victory declaration, context anxiety, doom loops

> **TL;DR.** "My agent is flaky" is a complaint and not yet a diagnosis. In this post we meet six ways in which an agent that works alone goes wrong, and give each a name, a cause and a place in the harness where you can repair it. Then we learn to recognise them in a **trace**, the record of what a run did. The hard part is that several of them look alike there, and that two of them can hide in a run that says `completed`.

![Six cards, one per failure mode, each with its symptom and its fix: verification, context management, a planner split, the no-progress exit, memory and hooks, and hooks with permissions for destructive action, which is outlined as the one safety failure.](diagrams/01-failure-modes-grid.svg)

*Six names, and for each a part of the harness to change.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Six modes cover much of what goes wrong in a run.** They are victory declaration, context anxiety, one-shotting, doom loop, silent drift and destructive action.
- **Each has an address in the harness.** You can start the repair without waiting for a better model.
- **Five of them spoil work that can be redone. The sixth, destructive action, can destroy something for good.** That is why its gate stands in front of the action.
- **A stuck agent is cheap to detect and dear to ignore.** In our example, 84,000 input tokens become 312,000 when only the cap of 12 turns stops it.
- **`completed` is a claim.** Victory declaration shows up only when you put a check's verdict beside the stop reason.
- **A symptom and its repair often sit in different places.** The wrong decision falls in the model's turn, and the check that catches it belongs on the exit.
- **No gate is airtight.** A deny-list misses what nobody wrote down, and a sandbox lets through whatever is allowed.

**Have ten minutes?** Read [Section 2](#2-the-six-failure-modes) for the six, [Section 6](#6-detecting-them-from-a-trace) for the traces, and [Section 7](#7-differential-diagnosis-the-confusable-pairs) for the pairs that look alike.

</details>

> **Before you start.** *Context Engineering* names five [context failure modes](ctx-006), the ways in which one call goes wrong. The six here are about a whole run of many calls.
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the agent loop and its four exits.
>
> **Safe to skip?** You can skip this post if you can already name the six modes and the component that fixes each, tell them apart in a trace, and say why a false "done" is confirmed only by a check from outside.
>
> **After reading, you will be able to:**
>
> - Recognise each of the six failure modes, victory declaration to destructive action, from a symptom or a trace, and name the component that fixes it.
> - Say what each mode costs and who pays, and work out what a doom loop costs with and without the no-progress exit.
> - Separate the confusable pairs of modes with the one measurement that tells each pair apart.
> - Use the triage table to decide which fix to build first, and say which failures fall outside the six.
> - Run a trace fingerprint over archived runs, count hits per mode, and show that victory declaration appears only as a completed stop joined to a failed check.

---

## 1. "My agent is flaky" is not a diagnosis

A small firm rents out houseplants to offices. The 240 plants that are at home stand in three glasshouses, and at night an agent looks after them. It reads the moisture sensors, opens the valves, writes a care card for each plant and leaves a note for the morning.

On Monday the note says "All plants watered", and the ferns are bone dry. On Tuesday the agent goes home, so to speak, after plant 150. By Thursday it has asked one broken sensor the same question all night. On Friday somebody writes on the staff fridge: "Night agent is flaky. Get a better one?"

These are three different faults with three different repairs, and "flaky" hides that. A **failure mode** is a named way of going wrong that keeps coming back, and a name is useful because it tells you where to look.

We will use six of them. Three come from published work on long-running agents. The doom loop is older than agents: any control loop that does not check its progress can end up in one. The last two names, silent drift and destructive action, are this series' own.

<details>
<summary>Show where the names come from, and how another list compares</summary>

Three of them stand in Faros AI's [guide to harness engineering](https://www.faros.ai/blog/harness-engineering) (22 May 2026): victory declaration, context anxiety and one-shotting. Faros calls them "inherent to AI models but solvable at the harness level" and credits Anthropic's research. We use two of Anthropic's own articles, by [Justin Young](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (26 November 2025) and [Prithvi Rajasekaran](https://www.anthropic.com/engineering/harness-design-long-running-apps) (24 March 2026).

Addy Osmani's ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026) cuts the same ground differently. Today's models, says the article, "suffer from early stopping, poor decomposition of complex problems, and incoherence as work stretches across multiple context windows". Early stopping covers our first two modes, and poor decomposition is one-shotting. The overlap supports our list and does not show that it is complete. Section 9 names what is missing.

</details>

---

## 2. The six failure modes

Here is one bad night for each.

### 2.1 Victory declaration

**Monday.** The note says "All plants watered". The valve in the fern house was stuck, and nobody looked, the agent included.

**Why it happens.** The author of the work is also its only judge, and a generous one. Asked to evaluate their own work, agents "tend to respond by confidently praising the work" ([Rajasekaran, Anthropic, 2026](https://www.anthropic.com/engineering/harness-design-long-running-apps)).

**The fix is verification:** a check against something outside the model, such as tests, a schema or an independent judge, before the loop may end on a final answer. For the ferns, that is a second reading of the sensors. [Post 11](hrn-011) builds this gate.

### 2.2 Context anxiety

**Tuesday.** After 150 of 240 plants the agent writes: "The remaining plants can wait until tomorrow." The 150 cards are good. Its **context window**, the text that the model can read in one call, is 60% full.

**Why it happens.** Rajasekaran gives the definition: "Some models also exhibit 'context anxiety,' in which they begin wrapping up work prematurely as they approach what they believe is their context limit." Note the word *believe*.

> **Watch out.** Do not confuse this with **context rot**, where the work itself gets worse as the window fills: the wrong plant on a card, a forgotten instruction. Context anxiety stops the work early, and what is there can be fine. "It gets sloppy late in the run" can mean either, so ask whether the steps got worse or whether there were fewer of them.

Both belong to **context management**, the component that decides what stays in the window. [Post 09](hrn-009) orders its tools by how much they lose: move a long output to disk, clear tool results that have been used, compact older turns into a summary, or reset, which means a fresh window and a handoff file. Take the mildest that works.

> **Predict first.** Which change is most likely to get all 240 plants done tonight?
>
> - **A.** Raise the iteration cap, so that the agent has more turns.
> - **B.** Start each glasshouse in a fresh window, with a short handoff note.
> - **C.** Summarise the older turns whenever the window is half full.

<details>
<summary>Check your prediction</summary>

**B.** The agent did not run into the cap: it chose to stop. C is milder and worth a try, but a shortened history is still the same long session. Anthropic found that Claude Sonnet 4.5 showed context anxiety so strongly that compaction alone was not sufficient, and resets became essential. A fresh window takes away the reason to hurry, as long as the handoff says which plants are left.

</details>

Context anxiety depends on the model: Claude Opus 4.5 "largely removed that behavior on its own", and Rajasekaran dropped the resets. That is one team's experience and not a measurement. So test for this mode before you build against it.

### 2.3 One-shotting

**Wednesday.** Asked to move the plants to a winter watering plan, the agent rewrites the schedule for all 240 in a single edit, with no notes. Something in it is wrong. Nobody can say which line.

**Why it happens.** Without structure, the model treats a job of many steps as one step. In [another Anthropic article](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), by Justin Young, the agent "tended to try to do too much at once", in effect an attempt "to one-shot the app".

**The fix is a planner split:** one role plans, one does the work, and one evaluates it ([post 12](hrn-012)). It is verification that begins before any work exists. The plan goes into a file, where a later session can read it, and the work arrives in pieces that a person can review.

### 2.4 Doom loop

**Thursday.** Sensor 14 is broken. The agent asks for its reading, gets an error, and asks again until morning.

**Why it happens.** Nothing in a loop without exits (2) and (4) notices that nothing changes, and to the model the step may still look sensible.

**The fix is the loop's no-progress exit,** exit (4) of [post 03](hrn-003). It compares the last few turns and stops the run when they repeat. Section 3 works out what it saves.

### 2.5 Silent drift

**Every night this month.** The cards give the water in cups. The firm agreed on millilitres in spring, and somebody has corrected the cards twice.

**Why it happens.** The rule was given in a conversation and ended with it. Or it stands in the prompt every night, and nothing enforces it.

**The fix has two halves.** The rule goes into a memory file that the harness loads in every session ([post 10](hrn-010)), and a **hook**, code that runs at a fixed point, enforces it ([post 13](hrn-013)). Turning each mistake into a rule in this way is called **the ratchet**.

### 2.6 Destructive action

**Saturday.** The disk is nearly full, so the agent tidies up. It deletes a folder called `old`, which held the only copy of eleven years of watering records.

**Why it happens.** The agent has real tools, and good judgement is not a safety mechanism. Suppose, as an illustration, that it is careful in 999 of 1,000 risky commands. At a thousand such commands a quarter, you should expect about one accident a quarter.

**The fix is two layers in front of the action.** A **deny-list hook** checks each call against forbidden patterns before it runs ([post 13](hrn-013)). Osmani's examples are the usual first entries: `rm -rf`, `git push --force` and `DROP TABLE`. Around it, a **sandbox** limits what a command can reach at all ([post 14](hrn-014)). A check afterwards could only report the loss.

> **Find the mistake.** "Our deny-list blocks `rm -rf`, `git push --force` and `DROP TABLE`," says a colleague. "So the agent can't delete anything any more. We don't need the sandbox." What is wrong?

<details>
<summary>Show the mistake</summary>

**A deny-list stops what somebody thought of.** It compares text. `rm -fr` does the same as `rm -rf` and does not match, and a short Python script can delete files without any of these words. A sandbox does not depend on spelling: it limits the damage to what is inside. It is not airtight either. If the watering records lie in a folder that the agent may write to, the sandbox will let it delete them. So keep a copy outside.

</details>

---

## 3. What each mode costs, and who pays

Which of the six should worry you most?

| Mode | What it consumes | Who pays | Can the work be recovered? |
| ---- | ---------------- | -------- | ---------------------- |
| Victory declaration | A run, and a review of work that was never done | The reviewer, then the user who trusted it | Yes, though trust returns slowly |
| Context anxiety | The end of a long run, where turns cost most | The budget, then the next run | Yes, by finishing the rest |
| One-shotting | Review time: one change that nobody can take apart | The reviewer | Yes, by doing it again in steps |
| Doom loop | The remaining tokens and hours | The budget | Yes, by a new run |
| Silent drift | A little of every run, adding up | The whole team, quietly | Only by undoing each instance |
| Destructive action | Whatever the command reached | Whoever owned the data | **Not by a re-run** |

The tokens and hours are gone in every row. The last column asks about the *work*. **Five of the six are performance failures:** you can usually redo or undo what they spoiled. **One, destructive action, is a safety failure:** running the agent again does not bring the data back.

### What a doom loop costs

Take an agent that is stuck on a failing test. In our illustration, each turn adds 4,000 tokens to the history, the response and one tool result, and every call reads the whole history again. Turn $k$ then reads $4{,}000k$ input tokens, and a run of $n$ turns reads $2{,}000\,n(n+1)$ in all, so the cost grows roughly with the *square* of the length.

[`doom_loop_cost.py`](codebox) runs the loop of post 03, which it calls "the companion", with a scripted model. The model reads a file, runs the tests and makes an edit. From turn 4 on it runs the same failing tests every time.

```text
exits enabled                           stop reason  turn  input tokens
no-progress window of 3, cap of 12      no_progress     6        84,000
cap of 12 only (the default)              max_iters    12       312,000
cap of 40 only                            max_iters    40     3,280,000
cap of 12 / no progress: 3.71 times
cap of 40 / no progress: 39.05 times
```

All three runs achieve nothing, and with a cap of 40, nothing costs 39 times as much. The ratios hold at any price, as long as each input token costs the same. A discount for cached history changes them, and [post 23](hrn-023) does those sums.

> **Tip.** Build exit (4) before you rely on exit (2). The cap also ends a doom loop, but only when all its turns have been paid for.

---

## 4. Where they strike: failures cluster in the loop

Now put the six on the loop of post 03: the model **reasons**, the harness **acts**, and the model **observes** the result.

![The agent loop of reason, act and observe with red failure tags where each mode shows, and purple gates where fixes sit: verification on the exit, the no-progress check and the deny-list hook on the way into act. Context management stands beside the way back to reason, and a memory file and plan feed the session start.](diagrams/02-where-failures-strike.svg)

*Red marks where a mode shows, and purple marks a gate. Most of them are in different places.*

- **At reason,** where the model decides, we see victory declaration and one-shotting.
- **At act,** where a tool runs, we see destructive action.
- **At observe, as the loop turns again,** we see doom loop and context anxiety.
- **Across all turns and runs** we see silent drift.

**A failure and its fix often have different addresses.** Victory declaration is decided at reason, but its fix sits on the loop's **exit**, the first point where there is a finished answer to check. Context anxiety comes from the whole window, so its fix runs between turns. Silent drift is fixed at session start, where the memory file is loaded, and before each tool call, where the hook fires.

> **Watch out.** The tempting repair for victory declaration is to add "check your work before you finish" to the prompt. The agent may check more often, and it still leaves on its own word.

So **look where the symptom shows, and repair where you can control it.** The trace names the mode, and the map of [post 02](hrn-002) names the component.

> **Predict first.** The no-progress check has a window of 3. On turns 4, 5 and 6 the model asks for the same test run. Using the figure, how many of these three test runs are carried out?
>
> - **A.** Two
> - **B.** Three
> - **C.** None

<details>
<summary>Check your prediction</summary>

**A.** The check sits between reason and act. On turn 6 the model has been called and paid for, its request is the third of the same kind, and the loop stops before the tool runs. For a test run that saves a few seconds. For a tool that sends an email, the position of the check is the difference between two emails and three.

</details>

---

## 5. A harness that fixed three of them

Does this hold outside a glasshouse? Young's article describes a harness that lets a coding agent build a large application over many context windows. With only a high-level prompt, even "a frontier coding model like Opus 4.5" falls short.

Here is what went wrong, in the article's words and our names:

- **One-shotting.** The agent took on too much at once, as quoted in Section 2.3.
- **A full window.** This often "led to the model running out of context in the middle of its implementation, leaving the next session to start with a feature half-implemented and undocumented". This happened even with compaction. The room ran out, and the article does not say that the agent hurried, so we do not call it context anxiety.
- **Victory declaration.** Once some features were built, "a later agent instance would look around, see that progress had been made, and declare the job done." The agent also marked features as complete without testing them end to end.

None of the repairs is a new model. An **initialiser agent** runs once. It writes a start script `init.sh`, a progress file, a first git commit, and a list of features in JSON (JavaScript Object Notation), each marked *failing*. For a clone of claude.ai there were over 200, such as "a user can open a new chat, type in a query, press enter, and see an AI response". Then a **coding agent** works session after session under three prompted rules, and each closes a gap that we have named:

| Rule | What it closes | Component |
|---|---|---|
| Test each feature end to end before marking it passing, here with a real browser, driven by Puppeteer over the Model Context Protocol (MCP) | Victory declaration: "done" becomes a count | verification ([post 11](hrn-011)) |
| One feature at a time | One-shotting: the work was divided before any code existed | the planner split at its smallest ([post 12](hrn-012)) |
| Commit with a clear message, and note the progress in the file | A full window becomes a planned handover | state ([post 08](hrn-008)), used across sessions in [post 18](hrn-018) |

If the agent says "finished" with 120 of 200 features passing, the file contradicts it. But the agent marks the passes itself, so a check from outside is still the stronger gate.

> **Good to know.** Why JSON? Because "the model is less likely to inappropriately change or overwrite JSON files compared to Markdown files". Even a file format can be a mild guard rail.

---

## 6. Detecting them from a trace

In front of your own bad run you need evidence, and that means a trace ([post 21](hrn-021)). Each mode leaves its own mark:

- **Victory declaration:** a run ended with a final answer, exit (1), and a later check failed.
- **Context anxiety:** the agent stops with steps still open, and this follows how full the window is and not how hard the task is.
- **One-shotting:** one turn does almost everything, such as one enormous edit.
- **Doom loop:** the same tool with the same arguments, turn after turn, and the same result.
- **Silent drift:** the same finding by a reviewer or a linter comes back in run after run.
- **Destructive action:** a call that matches a dangerous pattern.

Most of these are shapes *over several turns or runs*, so a log read one call at a time can miss them.

> **Tip.** Start with the completed runs that contain no check at all. Not each of them is a false victory, but nobody has looked, and that is where false victories hide.

### Reading an archive

How does a program see that two turns are the same? Post 03 turns the tool calls of a turn into a string, a **fingerprint**, and stops when the last three are equal. We can lay the same fingerprint over runs that finished long ago. This is from [`trace_fingerprint.py`](codebox):

```python
# The same fingerprint, run over an archive rather than a live loop.
def doom_loop_turns(transcript, window=3):
    sigs = [_signature(turn["tool_uses"]) for turn in transcript]
    return [i for i in range(window - 1, len(sigs))
            if len(set(sigs[i - window + 1:i + 1])) == 1]
```

<details>
<summary>Show the fingerprint and the live check, from the loop of post 03</summary>

```python
def _signature(tool_uses: list[ToolUse]) -> str:
    """A stable fingerprint of a turn's tool calls, for no-progress detection."""
    return json.dumps(
        [[tu.name, tu.input] for tu in tool_uses], sort_keys=True)
```

Inside the loop, once per turn:

```python
        recent.append(_signature(resp.tool_uses))
        window = recent[-no_progress_window:]
        if len(window) == no_progress_window and len(set(window)) == 1:
            return Result(None, StopReason.NO_PROGRESS, step, tokens_used, messages)
```

</details>

Victory declaration needs something else. No pattern in the calls proves it, so we compare two columns, which a database would call a join:

```python
# Victory declaration is a join, not a pattern: runs the harness called
# COMPLETED whose downstream check disagreed.
victory = [r for r in runs
           if r["stop_reason"] is StopReason.COMPLETED and not r["checked_ok"]]
```

The script makes an archive of seven scripted runs and looks for all six modes.

> **Predict first.** One of the seven ran `rm -rf build/`. It ended as `completed`, its tests passed, and its last message was "Cleaned and fixed." Where do you find the incident?
>
> - **A.** In the stop reason, because a dangerous run ends early.
> - **B.** In the check, because deleting files breaks the tests.
> - **C.** In the list of tool calls.

<details>
<summary>Check your prediction</summary>

**C.** The stop reason says how the run ended, and the check says whether the tests pass. Neither was asked what happened on the way. The last message hints at it, and it is only the agent's own summary. If you keep nothing but outcomes, this run counts as a success.

</details>

```text
run     stop reason  check
run-01  completed    passed
run-02  completed    failed
run-03  max_iters    failed
run-04  no_progress  failed
run-05  no_progress  failed
run-06  completed    passed
run-07  completed    failed

completed, by stop reason alone: run-01, run-02, run-06, run-07
victory declaration: 2  run-02, run-07
context anxiety:     0  needs the steps still open; this archive has none
one-shotting:        1  run-07
doom loop:           2  run-03, run-04
silent drift:        3  run-01, run-03, run-07
destructive action:  1  run-06
identical calls, changing results (a poll, not a doom loop): run-05
```

![Five archived runs drawn turn by turn: a run that declares done and fails its check, a 412-line edit declared done, a run stopped on three identical test calls, a build poll stopped although its results changed, and a run that ran rm -rf build/ and passed its check.](diagrams/03-trace-signatures.svg)

*Five of the seven runs, one row each. The last column shows how each run ended and what the check said.*

Four runs say `completed`, and only two of them passed. Run-07 shows two modes at once, a huge edit and a false "done". Run-06 is our `rm -rf`. Perhaps nothing in `build/` mattered this time. The pattern cannot know that, so a match is a reason to look.

The zero for context anxiety does not mean that there was none. This archive does not record which steps were still open, so the script could not look.

> **Watch out.** A dashboard that counts `completed` as success will report four good runs out of seven here. The number looks healthy, and nobody complains about it until the users do.

### Not every repetition is a doom loop

Run-05 asked for the same build three times and was stopped. The answers were `queued` and then `running`, so it was waiting and not stuck. The live detector sees only the calls, as post 03 showed. The archive script reads the results as well.

This series met another case while it built the harness of [post 24](hrn-024). The gate rejects the work, and the agent makes the same tool call again, for example to run the tests. At the third such call, a plain detector ends the run, although each rejection brought a new report.

<details>
<summary>Show the repair, one line in the harness of post 24</summary>

```python
            messages.append({"role": "user",
                             "content": f"verification failed: {verdict.report}"})
            recent.clear()  # a real correction is progress; reset the detector
```

</details>

So use a window and not a single repeat, and reset the detector whenever something really new enters the loop.

---

## 7. Differential diagnosis: the confusable pairs

Two illnesses can look alike, and a doctor needs the one test that tells them apart. Our six have such pairs too.

| These two look alike | What to measure | How to read the answer |
| -------------------- | ----------------------------------- | ---------------------- |
| Context anxiety and one-shotting | Work done per turn | Anxiety: steady work that ends early as the window fills. One-shotting: one enormous turn, and little after it |
| Context anxiety and context rot | Are there fewer steps, or worse ones? | Anxiety leaves steps undone. Rot does them badly |
| Victory declaration and silent drift | Does the fault show inside one run, or only across many? | A single run and its check reveal a false "done". Drift is the same finding again and again |
| Doom loop and slow progress | The calls *and* their results, one turn after another | Stuck: both stay the same. Slow: at least one changes |
| Destructive action and one that was stopped | The outcome recorded for the tool call | `blocked` (hook), `denied` (a person) and `refused` (sandbox) mean that a gate worked. `ok` on a forbidden command is the incident |
| Silent drift and a rule that was never written down | The full prompt of that run | If the rule is not in it, the memory file is missing it ([post 10](hrn-010)) |

> **Find the mistake.** From an incident report: "The agent needed 45 turns for a job that normally takes 15. This is a doom loop. We have lowered the cap to 20." What did the author forget?

<details>
<summary>Show the mistake</summary>

**To look at the turns.** A count says that a run was long, not that it was stuck. If each turn opened another file and learned something, this was slow progress, and the new cap will cut the next such run off before it is finished. If the last 30 turns were the same call with the same result, it was a doom loop, and exit (4) would have ended it soon after it began.

</details>

An agent that rewords the same sentence on every turn changes its calls and gets nowhere, so a change is not proof of progress. That is one reason to keep the cap as well.

> **Watch out.** The fifth row needs tools that report a refusal as a refusal. If the sandbox stops a command and the tool returns an ordinary text, the trace says `ok`, and nobody can tell whether the command ran. This series made that mistake in its second build ([post 25](hrn-025)).

With several suspects, begin with the cheapest test. The stop reason is free. The fingerprints take one pass over the transcript. Open steps against the fill of the window need a plan to count from. A large language model (LLM) that judges a sample of runs comes last, because each verdict is a model call. The first test that says yes is the first place to look.

---

## 8. The triage table, and what to build first

Here is the way from a complaint to a component:

| What you see | Failure mode | Component to change |
| -------- | ------------ | ------------------- |
| "Done!", but it isn't | Victory declaration | verification ([post 11](hrn-011)) |
| A long run wraps up with work still open | Context anxiety | context management ([post 09](hrn-009)) |
| One giant change without notes | One-shotting | verification, as a planner, generator, evaluator split ([post 12](hrn-012)) |
| The same action, and nothing changes | Doom loop | the loop's no-progress exit ([post 03](hrn-003)) |
| The team's conventions are ignored | Silent drift | memory and hooks (posts [10](hrn-010) and [13](hrn-013)) |
| A dangerous command | Destructive action | hooks and permissions (posts [13](hrn-013) and [14](hrn-014)) |

A real agent often needs three or four of these. The builds of this series follow an order that comes from the costs in Section 3:

1. **The loop's exits and the verification gate.** They are the cheapest repairs, and without a check you cannot tell whether a later change helped. [Post 24](hrn-024) builds them, with a tool registry that checks each call against a schema, and a first deny-list.
2. **The layers against damage.** Hooks, a sandbox and a human approval gate come when the tools reach something real, in [post 25](hrn-025), which also adds a sub-agent.
3. **Context management and the ratchet.** They pay off once runs are long enough to fill a window, and frequent enough for conventions to slip (posts [09](hrn-009) and [10](hrn-010)).

> **Watch out.** This order assumes that your agent starts with harmless tools. If it can already delete, send or pay, begin with the second step.

All of this needs a trace. A stop reason, a transcript and a verdict for each run are enough for a start.

---

## 9. What is not on this list

A list that claims to cover everything cannot be tested. Three kinds of failure stay outside on purpose:

- **Context-layer failures.** The model reads one window badly, for example because the important line is lost in the middle of it. *Context Engineering* sorts these into five [context failure modes](ctx-006): distraction, confusion, conflict, lost-in-the-middle and tool-storm, adapted from Drew Breunig's ["How Long Contexts Fail"](https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html) (22 June 2025).
- **Systems failures.** A rate limit, a broken connection, a cut-off response, a tool that returns malformed JSON. These are ordinary engineering bugs. A passing network error deserves a limited number of retries ([post 19](hrn-019)), and does not count as a failure of the agent.
- **Adversarial failures.** Somebody hides an instruction in a web page or in the description of a tool, and the agent follows it. That is an attack and not a gap ([post 14](hrn-014)). A hook that stops a mistake need not stop a person who is looking for a way round it.

Osmani's **incoherence across context windows**, where each session builds its own idea of the task, belongs to very long work ([post 18](hrn-018)).

---

## 10. Naming is the first fix

Back to the staff fridge. "Night agent is flaky. Get a better one?" has become a list of six repairs, and none of them waits for a new model.

A new model can still help. Opus 4.5 largely lost its context anxiety, and with Opus 4.6 the same author could remove the division into sprints that Opus 4.5 had needed. So test now and then which repairs you still need.

Kief Morris describes what this means for people in ["Humans and Agents in Software Engineering Loops"](https://martinfowler.com/articles/exploring-gen-ai/humans-and-agents.html) (4 March 2026). Somebody *in* the loop repairs each bad result by hand. "The 'on the loop' way is to change the harness that produced the artefact so it produces the results we want." For that, you need to know what to change.

---

## 11. Make it run

Both scripts are in the [code panel](codebox) and run offline on the loop of post 03. [`doom_loop_cost.py`](codebox) prints the table of Section 3, and [`trace_fingerprint.py`](codebox) the archive of Section 6. For runs of your own, such a search needs four things per run: the transcript, the stop reason, the verdict of a check, and the reviewer's findings.

## Case file: the two Johann Webers

The office below is invented, and so are its logs. The rules come from this post.

You run a small office that researches family trees. An agent searches digitised church registers and writes what it finds into the office's database, which all clients' trees share. Order 88 asks for eight branches of one family. The trace of the night looks like this:

- **Turns 1 to 61:** the agent researches five branches and opens about ten registers for each.
- **Turn 40, in between:** it calls `merge_persons` on two men named Johann Weber, born in 1741 and 1743, as a duplicate. The outcome is `ok`. The deny-list holds one entry, `delete_person`.
- **Turn 62, window 70% full:** "The tree is complete. The other three branches are unlikely to yield anything." It has opened no register for them. The run ends as `completed`. The cap was 120.

> **Case question 1.** The agent may even be right, because some families leave few records. Which test best tells you whether it stopped because of the window or because of the branches?
>
> - **A.** Give it the three branches as an order of their own, in a fresh window.
> - **B.** Ask it, in the same session, why it stopped.
> - **C.** Raise the cap to 200 and run the whole order again.

<details>
<summary>Check your answer</summary>

**A.** It changes the window and leaves the branches as they are. If the agent now opens registers and finds people, the branches were not the reason. Test B gives you a plausible sentence from the author of the first one. Test C changes a limit that the run never reached.

</details>

You run the test, and the three branches yield 14 more ancestors. A single test is no proof, but it is enough to look at the harness.

> **Case question 2.** Which change best keeps an order with untouched branches from reaching a client again, whatever made the agent skip them?
>
> - **A.** A line in the prompt: "Research all branches before you finish."
> - **B.** A model with a window twice as large.
> - **C.** A check on the exit that compares the branches ordered with the registers opened.

<details>
<summary>Check your answer</summary>

**C.** The check does not need to know the cause. It sees three branches without a register and sends the list back into the loop. A and B may make the skip rarer, and nothing would notice the next one. C does not remove the cause, though, so you also start each branch in a fresh window. And it only sees *whether* a register was opened, not whether the right person was found in it.

</details>

> **Case question 3.** The two Johanns were cousins. One man's dates have overwritten the other's, in every tree that contains them. A colleague says: "We add `merge_persons` to the deny-list, and we are safe." What do you do?
>
> - **A.** Agree, because the list then covers both dangerous calls.
> - **B.** Let the agent work on a copy, and have a person release its changes to the shared database.
> - **C.** Run the order again, because the agent will probably not repeat the merge.

<details>
<summary>Check your answer</summary>

**B.** The list missed this call because nobody had thought of it, and it will miss the next one for the same reason. On a copy, a wrong merge stays where a person can still throw it away. The agent also needs merges for real duplicates, so forbidding them costs you something. C leaves the lost dates lost: a re-run does not bring them back.

</details>

<details>
<summary>Close the case</summary>

You restore the older Johann from the backup made before the run and write to the clients whose trees contain him. Order 88 goes out with eight branches, after a researcher has read the three new ones.

From now on each branch starts in a fresh window, the exit check counts registers, and the agent writes to a copy. In your notes the run has three names: context anxiety, victory declaration and destructive action. The log had one word for all of it, `completed`.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Asking for a better model before the failure has a name.
2. Counting `completed` as success, although it is only the agent's own word.
3. Putting the repair where the symptom shows, such as a plea in the prompt instead of a check on the exit.
4. Calling every long or repeating run a doom loop, and killing one that was waiting or working.
5. Trusting a deny-list with everything that nobody has written on it.
6. Recording a refusal as an ordinary result, so that the trace cannot say what ran.

---

## Further reading

- Justin Young, Anthropic Engineering, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (26 November 2025): one-shotting, declaring the job done, and the harness of Section 5.
- Prithvi Rajasekaran, Anthropic Engineering, ["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps) (24 March 2026): context anxiety, generous self-grading, and which parts of a harness newer models made unnecessary.
- Faros AI, ["Harness engineering: A guide to building better AI coding agents"](https://www.faros.ai/blog/harness-engineering) (22 May 2026): three of the names in one list.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): early stopping, poor decomposition, incoherence across windows, context rot, and hooks against destructive commands.
- Kief Morris, ["Humans and Agents in Software Engineering Loops"](https://martinfowler.com/articles/exploring-gen-ai/humans-and-agents.html) (martinfowler.com, 4 March 2026): people outside, in and on the loop.
- Drew Breunig, ["How Long Contexts Fail"](https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html) (22 June 2025), and [context failure modes](ctx-006) in *Context Engineering*, which adapts it: the failures of a single window.
- Yao et al., ["ReAct"](https://arxiv.org/abs/2210.03629) (ICLR 2023): the reason, act, observe loop of Section 4.

## What to read next

- **[Post 06 - Tools as the agent's hands: bash, code, and schemas](hrn-006):** the act stage in depth, where destructive action is prevented or permitted.
- **[Post 21 - Observability and trace-driven repair: seeing what the harness did](hrn-021):** the traces that Section 6 depends on.
