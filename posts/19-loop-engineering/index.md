# 19 - Loop engineering: designing the loop that prompts the agent

> **TL;DR.** When a model runs in a loop, the loop writes most of its prompts, and the loop decides when to stop. In this post we design that loop: the order of its exits, a budget that is checked before the money is gone, and a note that lets the next run go on. Then we give it awkward cases, such as a reply that never arrives or an agent that goes back and forth. Several of them get past the guards without a single error message.

![One turn of the loop, reason, act, observe, with its exits in the order they are checked: before the model call, exit (2) when no turns are left and exit (3) when the next call would cross the budget; after it, exit (1), a verified final answer, then exit (4), no progress. Exit (1) leaves the result, each guard a handoff; a red dashed path shows a doom loop without (4) running on to (2).](diagrams/01-layered-exits.svg)

*One exit means that the work is done. The other three catch a run that is getting nowhere, and each of them owes the next run a place to start.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Four exits, in a fixed order.** Turns and budget are checked before the model call, the final answer and the stall after it. Only the final answer can mean success, and only if something has checked it.
- **Reserve before you spend.** Checked after the call, a ceiling of 200,000 tokens let 236,500 through. The reserve has to include room for the reply.
- **What you compare decides what you catch.** Repeated calls, unchanged files and an unchanged score are three different stalls. An agent that goes back and forth slips past the first two.
- **A failed call is not an exit.** Retry what is temporary, count the attempts apart from the turns, and remember that your SDK retries too.
- **In nested loops, the outer one reads outcomes and not activity.**
- **A guard exit leaves a handoff.** Check that file before you trust it: a torn one can still be readable.
- **A ceiling for one run does not limit the number of runs.** Loops that share a budget must take their share out before the call.

**Have ten minutes?** Read [Section 4](#4-reserve-before-spending) for the budget, [Section 5](#5-what-is-compared-decides-what-is-detected) for the stall, and [Section 8](#8-a-guard-exit-is-a-handoff-not-a-full-stop) for the handoff.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the agent loop and its four exits.
>
> **Safe to skip?** You can skip this post if you can already stop a run before the call that would cross its budget, say which stall signal a detector should compare, keep a provider's bad hour from eating the iteration cap, and resume a stopped run from a file instead of its transcript.
>
> **After reading, you will be able to:**
>
> - Give a loop four layered exits in the order they are checked, one intended and three guards, and say what each guard exit must leave behind.
> - Reserve budget before the call that would breach a ceiling, and treat a transient failure as a retry with backoff rather than as an exit.
> - Choose what a no-progress detector compares, a tool-call signature, an effect on disk or a verifier score, from the stall it has to catch.
> - Compose an inner verification loop inside an outer task loop, deciding each exit and the split of one budget at both scales.
> - Turn a guard exit into a handoff a second run resumes from, and place per-run, per-period and per-fleet ceilings on spend.

---

## 1. The question: what does an engineered loop carry that a bare one does not?

It is ten to eight, and your keys are gone. They are not in the coat pocket. You look on the shelf, and then in the coat pocket. You look in the kitchen, and then in the coat pocket. The fourth time, you turn the pocket inside out, in case it has been hiding something.

You are not lazy, you are very busy. What you lack is a rule: look in each place once, at eight o'clock take the spare key, and leave a note that says where you have looked, so that nobody else has to start with the coat.

An agent in a loop needs the same kind of rule, and it will not write one for itself. **Loop engineering** is the work of designing it: when the loop acts, what it feeds back, and above all when it stops.

The name became popular with Addy Osmani's ["Loop Engineering"](https://www.oreilly.com/radar/loop-engineering/) (on his [blog](https://addyosmani.com/blog/loop-engineering/) on 7 June 2026, on O'Reilly Radar on 22 June). It quotes two people who build with agents all day:

- Peter Steinberger: "You shouldn't be prompting coding agents anymore. You should be designing loops that prompt your agents."
- Boris Cherny, head of Claude Code at Anthropic: "I don't prompt Claude anymore. I have loops running that prompt Claude and figuring out what to do. My job is to write loops".

These are opinions from experience, and neither comes with a measurement. Osmani is careful, too: "I'm skeptical and you absolutely have to be careful about token costs". If the author relied entirely on automated loops for repairs, the article adds, "my product's quality would suffer".

> **Good to know.** Osmani puts loop engineering "one floor above the harness": the harness runs one agent, and the loop "runs on a timer, it spawns little helpers, and it feeds itself". This series puts the loop inside, as component 01 of eleven ([post 02](hrn-002)). What changes is who owns the exits: here, the harness.

[Post 03](hrn-003) built the four exits. Now we ask in which order they stand, what each one leaves behind, and what still slips through.

---

## 2. Layered exits

A guide by the [Tosea team](https://tosea.ai/blog/loop-engineering-ai-agents-complete-guide-2026) (a company blog, 16 June 2026) names the same four: "a verifier that confirms the goal is met, a hard maximum-iteration cap, a token or time budget, and no-progress detection". In our numbering, (1) is the exit we want, and the other three are **guards**:

| Exit | What fires it | What it tells you | What the run must leave behind |
|---|---|---|---|
| (1) final answer | the model finishes, and a check confirms the work ([post 11](hrn-011)) | the task is done | the result |
| (2) iteration cap | no turns are left | it did not get there in the turns allowed | the work so far, and a place to resume |
| (3) budget | the next call would cross the ceiling | it used up what the task was worth | the same, plus the spend |
| (4) no progress | the chosen stall signal repeats | busy without moving | the same, plus the signal that repeated |

"Layered" means that each guard catches what the others miss, and that they are checked in a fixed order. Post 03's project looks at (1), (3) and (4) after each model call, and takes (2) when its `for` statement runs out of turns. We make one change: Section 4 moves (3) in front of the call. The figure at the top shows the result.

Why does (1) come first after the call? Because one call can finish the job *and* trip a guard. A run that has succeeded should not go into the records as a failure.

Where do the numbers come from? Post 03 sizes the cap and the budget from the run's tokens, and [post 23](hrn-023) derives a ceiling from what the task is worth. Here we take them as given.

> **Watch out.** Questions to a person come *before* the exits, or nobody is left to ask them. [Post 15](hrn-015) asks at the second identical call, one turn ahead of exit (4), and at 80% of the budget, ahead of exit (3). A person who interrupts the run, and an approval that times out, stop it from outside. Neither is one of the four.

---

## 3. Loop engineering against a bare while-loop

The bare loop is `while not model_says_done(): step()`. It has one exit, and that one takes the model's word for it. [Post 05](hrn-005) calls the result victory declaration. If the model never says it is done, nothing in this line will.

The engineered loop is still short. This is [`run_loop.py`](codebox):

```python
def run_loop(step, goal_met, tokens_spent, *, max_iters=20, token_budget=200_000, window=3):
    """Drive `step` with four layered exits and return (stop reason, iterations).

    `tokens_spent` is required rather than optional: a meter that can be left
    out is a ceiling that silently defaults to off.
    """
    recent = []
    for i in range(1, max_iters + 1):                # exit (2): the bound on the for statement
        state = step()                               # one iteration of the loop
        if goal_met(state):                          # exit (1): checked first, the intended exit
            return "completed", i
        if tokens_spent() >= token_budget:           # exit (3): in arrears, after the spend
            return "budget", i
        recent = (recent + [state])[-window:]        # exit (4): the last `window` states identical
        if len(recent) == window and len(set(recent)) == 1:
            return "no_progress", i
    return "max_iters", max_iters
```

Every way out returns a *reason*. "`budget` at iteration 11" is the beginning of a diagnosis ([post 21](hrn-021)), and a loop that has merely stopped is a riddle.

> **Predict first.** An agent does the same useless thing on every step, and each step costs 50 tokens. The budget is 120 and the window is 3. Which reason does `run_loop` return?
>
> - **A.** `budget`
> - **B.** `no_progress`
> - **C.** Both, because both are true at step 3

<details>
<summary>Check your prediction</summary>

**A.** After step 3 the run has spent 150, and it has also seen three identical states. The function returns the first match, and the budget stands first. So the trace says "too expensive", somebody raises the budget, and the next run repeats itself for longer. The right reading was "stuck".

</details>

> **Tip.** Return one reason, and log *every* condition that was true at that moment. It spares you from giving more money to an agent that was looking in the coat pocket.

<details>
<summary>Show the output for four scripted runs, one for each exit</summary>

```text
run                               stop reason  iterations
goal reached at step 5              completed           5
50 tokens a step, budget 120           budget           3
the same state every step         no_progress           3
new states, no goal, cap 6          max_iters           6
```

</details>

What if `goal_met` itself crashes, because the test database is down? Then the exception goes straight through this loop. There is no reason and no handoff. Catch it, and end the run as an `error`. A check that hangs is worse, because no exit fires at all: give it a time limit. Do not turn it into "no score" either: three empty scores in a row look exactly like a stall.

Do not copy this function yet. Two of its lines are weak: the budget and the comparison.

---

## 4. Reserve before spending

Exit (3) in that sketch runs *after* `step()`, and post 03's `run()` does it in the same way. Such a loop cannot spend without limit, but it can overshoot by a whole call. And the call that crosses the line comes late in the run, when the history is long and calls are expensive. A ceiling that you check afterwards is a receipt.

Let's see how much that is. We take the running example of [post 23](hrn-023), with illustrative sizes: the first request sends 6,000 input tokens, and each later one 3,100 more. The ceiling is 200,000. These are the last three iterations:

| Iteration | Tokens sent | Total so far | Checked after the call | Reserved before the call |
|---|---|---|---|---|
| 9 | 30,800 | 165,600 | goes on | goes on |
| 10 | 33,900 | 199,500 | goes on | goes on |
| 11 | 37,000 | 236,500 | stops, 36,500 too late | refused, at 199,500 |

The first loop reports that it stopped on its 200,000-token budget, and sends you a bill for 236,500, about 18% more. The second one stops 500 tokens short.

[`layered_loop.py`](codebox) gets there without touching post 03's `run()`. Its **controller** wraps the model, so every call has to pass through it, and it refuses a call that does not fit. Do not copy it yet:

```python
        need = request_size(n)                       # the history about to be sent: assembled, so known
        if self.spent + need > self.budget:          # exit (3), reserved: stop BEFORE the call that would breach it
            self.refused = (n, need)
            raise BudgetReserve(n)
```

> **Find the mistake.** "We know the size of the request before we send it," says a colleague, "and we refuse it if it does not fit. So we can no longer go over the ceiling." What is missing?

<details>
<summary>Show the mistake</summary>

**The answer costs tokens too, and nobody knows yet how many.** We gave the controller a tenth reply of 4,000 tokens. The request fitted, the reply did not, and the run ended at 203,500 of 200,000. With 4,000 tokens kept free for the reply, the controller refuses call 10 and stops at 165,600.

</details>

So reserve the request *plus* the `max_tokens` that you allow for the reply, which the code above does not do. The size of the request is an [estimate](https://platform.claude.com/docs/en/build-with-claude/token-counting) too, so leave a margin. You will sometimes stop a call too early, which is the price of a ceiling that holds. Results of tools join the next request, which gets a check of its own.

> **Good to know.** Products check afterwards as well. The Claude Agent SDK has `max_turns` and `max_budget_usd`, and both are off by default. It compares the spend with the cap when a response has arrived, so you can pass the cap by that one response, plus whatever running sub-agents still spend. "Leave headroom", say the [docs](https://code.claude.com/docs/en/agent-sdk/agent-loop) (checked on 24 December 2026).

A deadline in seconds needs the same care. The question is "is there time for another iteration?", and not "is the time up?". You can cut off a call that is running, and you may still have to pay for it.

---

## 5. What is compared decides what is detected

Exit (4) compares this turn with the last ones. *What* it compares does all the work. Comparing the whole state finds an agent that repeats itself exactly. Here are three signals with a sharper eye, from cheap to expensive:

- **The tool-call signature:** the name of the tool and its arguments. Post 03's project builds it with sorted keys, so the same arguments in another order do not count as something new.
- **The effect on disk:** a diff, a new commit, a different hash of the files. If nothing has changed, the agent is not building anything, however varied its calls look. The Ralph loop counts turns without a commit in this way ([post 18](hrn-018)).
- **The verifier's score:** a check that reports a distance, such as the number of failing tests. If the distance stays the same, the agent is not getting closer.

[`stall_signals.py`](codebox) tries them on four scripted traces. A detector fires when its last three values are the same:

```text
trace                                  signature  effect on disk  verifier score
doom loop: the same call                  turn 3          turn 3          turn 3
wandering: new calls, no edits             never          turn 3          turn 3
busy edits, no closer                      never           never          turn 3
healthy: tests 3, 2, 1, 0                  never           never           never
```

It looks as if the third column wins. But each signal also has its false alarms. An agent that waits for a build changes nothing on disk. A large refactoring may need ten good steps before the first test turns green. So choose the signal for the stall that you have *seen* in your traces. And keep the window wide enough that an honest second try is not taken for a stall. Post 03 defends a window of three.

> **Predict first.** An agent sets the port in a configuration file to 8080. The tests fail, so it sets it to 8081. They fail again, so it goes back to 8080, and so on. You watch the signature *and* the files, each with a window of three. When does exit (4) fire?
>
> - **A.** On turn 3
> - **B.** On turn 5, when 8080 comes up for the third time
> - **C.** Never

<details>
<summary>Check your prediction</summary>

**C.** Both detectors ask whether the last three values are *all the same*. In 8080, 8081, 8080 they are not, and they never will be. The coat pocket and the shelf, for ever. If you have a score, it catches this on turn 3, because the number of failing tests does not move.

</details>

There is a cheap repair for the files as well: look at the last six turns, and stop if they contain only one or two different states. In our test that fires on turn 6. It says nothing about an agent that walks in a circle of three or more. For that, the cap remains.

---

## 6. A failed call is not an exit

So far every call got an answer. In a real week, some do not. A loop that stops at each failure is fragile. A loop that repeats a failed call for ever runs away, and none of our exits notices, because the turn never ends.

The first step is to sort the failures. These are the codes of Anthropic's application programming interface ([API errors](https://platform.claude.com/docs/en/api/errors), checked on 24 December 2026):

| What came back | What it is | What the loop should do |
|---|---|---|
| 429 `rate_limit_error` | too many requests, and it will pass | wait as long as the `retry-after` header says, then retry |
| the same 429, with the code `enforced_spend_limit_reached` | your monthly spend cap: no `retry-after`, and it keeps failing | stop, and report it as a budget problem |
| 529 `overloaded_error`, 500 `api_error` | trouble on the provider's side | retry a few times, with growing pauses, unless the header `x-should-retry` says `false` |
| 504 `timeout_error`, or no reply | unknown: the work may have been done | retry if a second copy does no harm |
| 400 `invalid_request_error` | a mistake in your request, or a spend limit that you set yourself | stop and show it, because the same request will fail again |
| stop reason `refusal` or `max_tokens` | not an error: a turn that ended in another way | handle it as in post 03 |

The number alone does not decide. OpenAI also uses 429 both for a passing rate limit and for an empty account, and 503 for an overloaded model ([error codes](https://developers.openai.com/api/docs/guides/error-codes), checked on the same day). Read the code inside the body too.

### Count attempts apart from iterations

The iteration cap is there to limit *work*, and a retry does no work. So the controller keeps a second counter:

```python
        attempt = 0
        while True:
            try:
                resp = self.model.respond(system, messages, tools)
                break                                # one iteration, however many attempts it took
            except TransientError as err:            # 429, 529, a timeout: worth another attempt
                attempt += 1
                if attempt >= self.max_attempts:     # a retry budget, not a fifth exit: the run ends as an error
                    raise RetriesExhausted(n) from err
                delay = self.base * 2 ** (attempt - 1) * (1 + self.rng.random())   # backoff with jitter
                self.retries.append((n, attempt, err.kind, delay))
                time.sleep(delay)                    # spends wall-clock, not tokens
```

**Backoff** means that each pause is about twice as long as the last. **Jitter** is the random part, so that a hundred clients do not all come back in the same second. If the provider stays down, the run ends as `error`. That is a fifth value in the trace, and an honest one. Our toy has no `retry-after` to read, so add that before you use it.

> **Predict first.** Anthropic's and OpenAI's Python SDKs (software development kits) retry a failed request twice by default. Your loop around the SDK allows four attempts for each call. The provider is down. How many requests can one call of your loop send?
>
> - **A.** 4
> - **B.** 12
> - **C.** 6

<details>
<summary>Check your prediction</summary>

**B.** Each of your four attempts is three requests: the first one and two retries. The two layers multiply. Your log shows four attempts, and the provider sees twelve. Let one layer do the retrying, and set the other to zero with `max_retries=0`.

</details>

### Charge what may have been spent

Take the numbers for the meter from the usage that the provider reports. An attempt without a reply reports nothing, and you may still have to pay for it. In [`awkward_loops.py`](codebox), call 4 times out twice after the provider has done the work. The controller's meter shows 199,500 tokens, and the bill could show up to 230,100. So charge such an attempt at its estimate. Ours does not.

> **Watch out.** Repeating a *model* call mostly costs money. Repeating a *tool* call can send the invoice twice. If a tool that writes something times out, look first whether it has worked, or give the action a key so that the receiver ignores a second copy ([post 16](hrn-016)).

### Waiting takes time as well

A pause costs no tokens. A run that waits twenty minutes between two attempts is far from its token ceiling, and perhaps long past its deadline. So a pause has to fit into the time budget, and that includes the pauses of the SDK, which your loop never sees.

---

## 7. Composing loops

Real systems are loops inside loops. The verification loop of post 11 gets *one step* right: it tries, checks and tries again. The Ralph loop of post 18 makes *progress across steps*, with one task for each fresh context. Put the first inside the second, and you have a common design:

![An outer task loop containing an inner verify-and-retry loop: pick the next task, generate and check it through a purple gate with retries, then commit and advance. One run budget feeds both. The inner loop reports verified or unverified to the outer one, and a red unverified card marks the stall: busy retries look like progress unless the outer detector reads outcomes.](diagrams/02-nested-loops.svg)

*The inner loop sends one word upwards, verified or unverified. That word is what the outer loop should count.*

Each loop needs all four exits, at its own scale:

| Exit | Inner loop: get one step right | Outer loop: move from step to step |
|---|---|---|
| (1) final answer | the check of this step passes | the acceptance check passes on every criterion of the spec |
| (2) iteration cap | a cap on attempts, five by default in post 11's project | a cap on tasks for the whole run |
| (3) budget | a share for this task | the ceiling of the run, which is what you pay |
| (4) no progress | the same failure report again and again | no new commit, or several unverified tasks in a row |

> **Watch out.** An inner loop that fails five times is a hive of activity: new code, new reports, new states. An outer detector that watches activity sees a healthy run. Let it read the inner loop's **outcome** instead. Three tasks in a row that end unverified are a stalled run, however busy the transcript looks.

How do you split one budget over many tasks? There are two common ways, here with illustrative numbers:

- **A fixed share.** With 200,000 tokens and ten tasks, each gets 20,000. This is predictable and wasteful: a task that needs 30,000 fails, while nine cheap ones leave their rest unused.
- **A shared pool with a cap for each task.** Each task takes what it needs, up to a fifth of the pool, say. Nothing is left lying about, and one hopeless task can burn that fifth before it is stopped.

Ask who is waiting. A person in front of the screen wants a predictable limit for each task. A run in the background can live with the pool ([post 23](hrn-023)). [Post 12](hrn-012) divides the same work by role instead of by depth, into planner, generator and evaluator.

---

## 8. A guard exit is a handoff, not a full stop

Exits (2), (3) and (4) all say: the run did not finish, and something caught it. The usual next line of code is `raise`. It throws away everything that you have paid for so far. A guard exit owes the next run three things.

**The work itself, at a clean point.** Files and commits survive on disk ([post 08](hrn-008)). Stop between two iterations and not in the middle of a tool call, because half an edit is worse than none. The Ralph loop commits once per task for this reason.

**A note.** "`budget` at iteration 10" says why the run stopped, and not where it stood. The handoff file of post 08 has four fields: Spec, Done, Next and State. The next run gets a **fresh context** and reads this file instead of the old transcript.

**A word to a person, if the reason calls for one.** A loop that stops silently at midnight has stopped until somebody happens to look.

Let's play it through. Thirteen modules have to be migrated, with one tool call each, and the ceiling is 200,000. On call 4, run 1 meets a rate limit and an overload. Both are retried, and neither costs an iteration. Then the reserve refuses call 11. Run 1 writes the handoff and stops, and run 2 starts from that file alone:

![Two runs, one bar per model call. Run 1 makes ten calls from 6,000 to 33,900 input tokens, call 4 retried twice; the purple reserve gate refuses call 11, 37,000 tokens, at 199,500 spent: exit (3), budget. A green handoff file records m01 to m10 done, m11 to m13 next. Run 2, built from the file, makes four calls, 42,600 tokens, and ends on exit (1).](diagrams/03-after-a-guard-exit.svg)

*Run 2 begins with small, cheap calls again, because it does not carry the history of run 1.*

Do not read too much into the happy end. The model is scripted, and nothing here checks its last sentence, "All 13 modules migrated". A real loop puts the gate of post 11 there.

### Can you trust the note?

The script writes the file under another name, renames it and reads it back, as post 08 advises. That protects against a crash while writing. We tried three other accidents:

| What happened to the handoff | What our code does |
|---|---|
| cut off before "Next" | the field is missing, so the resume step stops with an error |
| cut off *inside* "Next" | reads "Migrate m11, m1", and run 2 still ends as `completed` |
| the tool had reported "error: could not migrate m01" | m01 **counts as done**, because any tool result counts |

A torn note that still makes sense is the dangerous kind. For a list of tasks there is a simple test: Done and Next together must give exactly the list in the Spec. It finds the second accident, and not the third.

> **Watch out.** A note can be perfect and out of date. Perhaps a colleague finished m11 over lunch. So State should name a commit, which can be compared with the files. Our script leaves that out. If the two do not match, stop and find out why before you change anything.

**The exit that you want returns a result. A guard exit returns a result *and* a place to resume from.**

---

## 9. Guardrails against runaway spend

With a reserve, one run stays under its ceiling, as far as the estimate holds. What about two hundred runs?

In June 2026 TechCrunch, relaying Bloomberg, [reported](https://techcrunch.com/2026/06/02/uber-caps-employee-ai-spending-after-blowing-through-budget-in-four-months/) that Uber had set a monthly cap of 1,500 dollars per employee and per agentic coding tool, among them Claude Code and Cursor. Each employee can see the usage on a dashboard, and the cap can be exceeded with permission. Before that, the company had reportedly encouraged staff to use AI "as much as possible" and ranked them on internal leader boards. In April its chief technology officer said that the AI budget for the whole year was gone, after four months.

We do not know how those runs ended. Every single one may have stopped at its own ceiling, and the money would be gone all the same. So a system needs up to three ceilings, in three places:

- **Per run:** exit (3), inside the loop. This is the only one that our controller has.
- **Per person or agent, per period:** a meter outside the loop, which adds up runs and refuses to start the next one. It stops a scheduler that starts a well-behaved loop two hundred times in one night. Providers offer such spend limits for a whole organisation (Section 6).
- **Per fleet:** one pool for all agents that work at the same time ([post 17](hrn-017)). Without it, ten careful agents with 200,000 tokens each can spend two million.

> **Predict first.** Two loops share a pool, and 40,000 tokens are left. At the same moment, each looks at the pool, sees that its next call of 30,000 fits, sends it, and pays afterwards. How much do they spend?
>
> - **A.** 60,000
> - **B.** 30,000, because the second call is refused
> - **C.** 40,000, because the pool cannot go below zero

<details>
<summary>Check your prediction</summary>

**A.** Both looked before either had paid, and both were right at that moment. A check and a payment with a gap between them are not a reservation. Take the 30,000 out of the pool *in the same step* as the check, for example under a lock, and give back what is left over after the call. Then the second loop finds 10,000 and is refused.

</details>

> **Good to know.** A schedule needs an end as well. In Claude Code, a recurring task started with `/loop` expires 30 days after you create it, and before v2.1.330 it was 7 days ([docs](https://code.claude.com/docs/en/scheduled-tasks), checked on 24 December 2026). That limits days and not dollars.

### Tokens are not money

A token has no fixed price. On Claude Sonnet 4.6, a million input tokens cost 3 dollars, a million output tokens 15, and a million tokens read from the cache 0.30 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked on 24 December 2026). One token can cost fifty times as much as another. On Sonnet 5.6 it is a hundred times. A run that writes more, or that loses its cached history, gets dearer at the same number of tokens ([the economics of context](ctx-005) in *Context Engineering*).

So count in tokens, because the loop can do that, and choose the number from the money. Do not rely on the cache discount in your reserve: a read is cheaper than normal input, but storing the text for the first time costs 1.25 times the input price, or twice for an hour.

---

## 10. Make it run

The four scripts in the [code panel](codebox) call no model. `layered_loop.py` drives post 03's project, which it calls "the companion", and `awkward_loops.py` holds the cases in which something goes wrong. In its output, look for the lines that sound fine and are not.

<details>
<summary>Show the output of the awkward cases</summary>

```text
long reply, only the request reserved  budget after call 10, 203,500 of 200,000 spent
long reply, 4,000 reserved for it too  budget after call 9, 165,600 of 200,000 spent
budget and stall in the same step      budget at iteration 3
call 4 times out twice                 meter 199,500, up to 230,100 on the bill
back and forth: signature              never
back and forth: effect on disk         never
back and forth: verifier score         turn 3
back and forth: 2 values in 6 turns    turn 6
the check crashes                      no stop reason, no handoff: the test database is down
the check returns nothing              no progress on turn 3
handoff cut off inside Next            read without complaint: Migrate m11, m1
handoff cut off before Next            field missing
a tool reported an error for m01       m01 counted as done
two loops look, then spend             60,000 spent of 40,000
two loops take before they call        30,000 spent of 40,000
```

</details>

<details>
<summary>Show the output of the two runs with a handoff</summary>

```text
illustrative run: request n sends 6,000 + 3,100 (n - 1) input tokens; ceiling 200,000
run                                      stop_reason  iterations    tokens
companion run(), budget after the call        budget          11   236,500
run 1, reserve before the call                budget          10   199,500
  refused call 11: 199,500 spent + 37,000 next = 236,500 > 200,000
  call 4, attempt 1: rate_limit_error (429), retried after 0.017 s
  call 4, attempt 2: overloaded_error (529), retried after 0.036 s
  handoff written, read back: Done m01, m02, m03, m04, m05, m06, m07, m08, m09, m10 (10 of 13). Next m11, m12, m13
run 2, fresh context from the handoff      completed           4    42,600
  answer: All 13 modules migrated.
provider down on call 2, 4 attempts            error           1     6,000
arrears overshoot: 36,500 tokens, 18.2% past the ceiling
```

With a ceiling of 400,000, both loops would finish in one run of 14 iterations and 366,100 tokens, and no handoff would be needed.

</details>

## Case file: beds for four double basses

The orchestra below is invented, and so are its numbers. The rules come from this post.

You help a youth orchestra with its summer tour: 62 people, nine towns, eleven days. An agent plans it, town by town. For each town, an inner loop looks for beds, a coach and a rehearsal room. A script checks the plan against five rules, for example "at least 62 beds" and "the four double basses are locked up at night".

On Monday morning the run has stopped with `budget`. Five towns are done, and the sixth is Ghent. In the last twelve turns the agent has proposed the Canal Hostel, then the Abbey Hostel, then the Canal Hostel again. The Canal has 70 beds and nowhere to lock up a double bass. The Abbey has a cellar with a lock, and 48 beds. Each time, the script reports the same thing: four of five rules met.

> **Case question 1.** A colleague suggests doubling the budget, since only one rule is still open. What do you do?
>
> - **A.** Double it. Four of five is close, and three towns are still to come.
> - **B.** Decide yourself how the basses may spend the night, write that into the spec, and let a new run go on from Ghent.
> - **C.** Widen the window of the stall detector, so that the agent gets more time to choose.

<details>
<summary>Check your answer</summary>

**B.** The trace says `budget`, and the last twelve turns say "stuck". Neither hostel meets all five rules, so more money buys more trips between the two. Perhaps a third hostel exists, but the agent has stopped looking for one. Which rule may bend is not the agent's decision. C makes a detector slower that has already failed to notice an A, B, A, B.

</details>

You allow the basses to sleep in the locked rehearsal room, 300 metres from the Canal Hostel. Before you start the new run, you read the handoff. Under State it says: "Coach Ghent to Lille, 14 July: booking request sent, no reply after 60 seconds."

> **Case question 2.** What should the new run do first about the coach?
>
> - **A.** Ask the coach company's system whether a booking for 14 July exists.
> - **B.** Send the booking again, since a request without a reply has failed.
> - **C.** Tick it off, since the request was sent.

<details>
<summary>Check your answer</summary>

**A.** No reply means "unknown", and not "no". With B you may end up with two coaches and two invoices. With C, 62 young people may be standing in Ghent with four double basses and no coach. A question that only reads can be repeated as often as you like.

</details>

The last three towns are independent of each other, so you want to plan them at the same time, with three loops. The treasurer allows 300,000 tokens for all three together, and not one more.

> **Case question 3.** Which arrangement keeps that promise best?
>
> - **A.** Each loop gets a ceiling of 300,000 and reserves before each call.
> - **B.** Each loop looks at the shared pool before a call, and pays when the reply has arrived.
> - **C.** Each loop takes the request and the longest allowed reply out of the shared pool before a call, and gives back the rest.

<details>
<summary>Check your answer</summary>

**C.** With A, each loop is well behaved and together they may spend 900,000. With B, all three can look at the same rest and all three can spend it. C can stop a loop a little too early, and then that loop leaves a handoff. What remains open is the attempt without a reply: do not give its tokens back until you know what became of it.

</details>

<details>
<summary>Close the case</summary>

The coach had been booked after all, once. The new run finishes Ghent in three turns, and the three loops plan the last towns for 212,000 tokens. One rule is added: if the script reports the same number of open rules three times in a row, the loop asks you before it goes on.

The rehearsal room in Ghent turns out to have the best lock of the whole tour. The key to it is, on the evening of the concert, in somebody's coat pocket.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Checking the budget after the call, or forgetting that the reply costs tokens too.
2. Reading `budget` in the trace, and not seeing that the run was also stuck.
3. A stall detector that looks only for exact repetition.
4. Counting retries as iterations, or retrying in two layers at once.
5. An outer loop that takes the inner loop's activity for progress.
6. Stopping without a handoff, or trusting a handoff because it can be read.
7. Taking a ceiling for one run for a limit on spending.

---

## Further reading

- Addy Osmani, ["Loop Engineering"](https://www.oreilly.com/radar/loop-engineering/) (O'Reilly Radar, 22 June 2026, first on his [blog](https://addyosmani.com/blog/loop-engineering/)): from prompting the agent to designing the loop, and why the author stays sceptical.
- Tosea team, ["What Is Loop Engineering? A Complete Guide from Prompt to Harness Engineering (2026)"](https://tosea.ai/blog/loop-engineering-ai-agents-complete-guide-2026) (16 June 2026): the four exits, and escalation to a person when a loop is stuck.
- Cobus Greyling, ["Loop Engineering"](https://cobusgreyling.medium.com/loop-engineering-62926dd6991c) (Medium, 9 June 2026): an unattended loop as five building blocks (scheduling, worktrees, skills, plugins and connectors, sub-agents), held together by state on disk.
- Lucas Ropek, ["Uber caps employee AI spending after blowing through budget in 4 months"](https://techcrunch.com/2026/06/02/uber-caps-employee-ai-spending-after-blowing-through-budget-in-four-months/) (TechCrunch, 2 June 2026): a ceiling per person, tool and month.
- Anthropic, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (19 December 2024): agents as "LLMs using tools based on environmental feedback in a loop", where "it's also common to include stopping conditions".
- Anthropic, [API errors](https://platform.claude.com/docs/en/api/errors), and OpenAI, [rate limits](https://developers.openai.com/api/docs/guides/rate-limits): which failures to retry, how long to wait, and what the SDKs do by default.
- Anthropic, [`/goal`](https://code.claude.com/docs/en/goal) (Claude Code documentation): a second model judges after each turn whether the goal is met. It reads the conversation and runs no commands itself.
- [The economics of context](ctx-005) in *Context Engineering*: the price of one call, and prompt caching.

## What to read next

- **[Post 20 - The SDK and framework landscape: Agent SDK, LangGraph, and peers](hrn-020):** what the big SDKs have already decided about exits, retries and budgets.
- **[Post 24 - Build #1: a minimal agent harness from scratch](hrn-024):** the loop, its exits and a verification gate in one harness that runs.
