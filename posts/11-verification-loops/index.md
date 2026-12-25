# 11 - Verification loops: tests, self-critique, fail-fast

> **TL;DR.** An agent that says "done" has told you what it believes. In this post we put a **verification gate** between that sentence and the end of the run: a check that the work has to pass before the loop may stop. We build the loop that feeds each failure back to the model, and we work out what a run costs when nothing checks it. Then we look at the gate itself, because a check can be unreliable, it can be cheated, and for some tasks there is none.

![The loop as one card sends a candidate final answer, exit (1), into a purple verification gate. Pass leads to done, verified; a hit cap of max_attempts=5 leads to unverified, flagged; fail sends the failure report back into the loop in red as the next observation. Below, the demo run of the post's project: attempts 1 and 2 fail with the same report, is_prime(1,) == True, expected False, and attempt 3 passes all 7 cases.](diagrams/01-verification-gate.svg)

*A final answer does not end this run. The gate checks it first, and a failure goes back into the loop as the next thing the model reads.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **A final answer is a belief.** It says that the model thinks it is finished. Only a check outside the model can say more.
- **Use the cheapest repeatable check that covers the risk.** That is a schema, a compiler or a test suite. Pay for a judge model only when nothing mechanical will do.
- **Asking the model to review its own work is a first pass and not a gate.** Without an outside signal, self-correction did not help on reasoning tasks, and at times it made the answers worse.
- **Say nothing on success, and a lot on failure.** Hand the full failure report back to the model, limit the number of attempts, and stop when the report stays the same.
- **Late steps are the expensive ones.** In our example, an unnoticed error at iteration 2 of 12 wastes 92% of the steps and 98% of the input tokens.
- **The gate can fail too.** A flaky test makes an agent repair code that was fine, and an agent that can edit the tests has no gate.
- **Check before an action that you cannot undo.** Afterwards, the check can only tell you what went wrong.

**Have ten minutes?** Read [Section 4](#4-feeding-failures-back-success-is-silent-failures-are-verbose) for the loop, [Section 5](#5-the-economics-of-an-unverified-run) for the bill, and [Section 7](#7-the-verifier-can-be-gamed) for the ways round a gate.

</details>

> **Before you start.** [Evaluation](ctx-020) in *Context Engineering* scores a finished output, offline and after the fact. Here the check sits *inside* the run, and its verdict decides what the loop does next.
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the agent loop and its four exits.
>
> **Safe to skip?** You can skip this post if you can already gate a loop's exit on tests that the agent cannot edit, say why a model's review of its own work is not a gate, stop a correction loop that has stalled, and compare the cost of an error caught at once with one caught at the end.
>
> **After reading, you will be able to:**
>
> - Gate the loop's final-answer exit on ground truth, choosing the cheapest verifier that covers the risk.
> - Explain why self-critique skews positive, and why it can be a first pass but never the only gate.
> - Feed a failing check back into the loop so that success is silent and failure is verbose, with a cap and a no-progress exit on the retries.
> - Price an unverified run against a gate on every step, and decide where a gate belongs, including before an action that cannot be undone.
> - Handle a flaky or gameable verifier, and score a task on verifier's rule to say which gate it admits.

---

## 1. The question: why is the model's word not enough?

It is Friday evening at a small ferry company. The summer timetable has to go online as a data file, 412 sailings in all, and you leave the job to an agent. On Monday its last message is waiting for you: "Done. All sailings converted and checked."

At ten past nine the harbour office calls. According to the website, a boat leaves the island at 08:40 and arrives at 07:10.

The agent did not have to lie to write that message. It stopped at exit (1) of [post 03](hrn-003), the final answer: the model finished its turn and asked for no more tools. That tells us that the model *believes* the work is finished. Nothing in the loop asked whether it was. [Post 05](hrn-005) named this failure **victory declaration**.

The repair is a **gate** on that exit. Before the loop may stop, we check the candidate, meaning the work as it stands, against something outside the model's own judgement. If it passes, the run ends *verified*. If it fails, the failure goes back into the loop as the next observation. If the attempts run out, the run ends *flagged as unverified*, instead of being quietly accepted.

*When* we check matters as much. A check after each step can find an error where it was made, and a check at the end lets later steps build on it. Faros AI's guide (22 May 2026) calls the first kind a "fail-fast mechanism" that "prevents minor early-stage mistakes from compounding into large, unrecoverable failures".

---

## 2. Tests are the agent's ground truth

So what should the gate check against?

> **Predict first.** The file has 412 sailings, and three of them arrive before they depart. Which is the cheapest check that will find all three every time?
>
> - **A.** A few lines of code that compare the two times of each sailing.
> - **B.** A check that every sailing has all its fields, and that each time is written correctly.
> - **C.** A second model that reads the file and says whether it looks right.

<details>
<summary>Check your prediction</summary>

**A.** The rule is mechanical, so code can test it on every sailing, for almost nothing and with the same result each time. Check B passes this file: "07:10" is a perfectly well-formed time. The second model may well notice the problem, but it costs a model call, and nobody can promise that it notices all three in a list of 412.

</details>

A check is only as good as its **ground truth**, the thing outside the model that it compares the work with. The strongest kind is executable: code decides, whatever the model thinks it did. Here are four verifiers, from cheapest to dearest. The last one gives an opinion, and it stands in when there is no ground truth:

- **Schema validation.** Does the output parse, and does it have the right fields and types? This costs next to nothing and proves the *shape* of an answer, never its content. [Post 06](hrn-006) validates a tool call in this way before it runs, and [structured output and guardrails](ctx-021) in *Context Engineering* does it for what the model returns.
- **A compiler or a type checker.** Code that the compiler rejects does not run. A type checker for Python is strong and not infallible: correct code can fail a strict `mypy` or `pyright` run because of a missing stub, or because the checker cannot follow the reasoning. That is why `# type: ignore` exists.
- **A test suite.** This is the usual ground truth for a coding agent, because a failing test says precisely what is broken. Tests that the agent did not write deserve the most trust.
- **An independent judge.** Is this notice to passengers clear? Where no program can decide, a separate model can grade the work against a rubric. It costs a model call, it can be wrong, and its independence matters ([post 12](hrn-012)).

> **Good to know.** The benchmark SWE-bench grades agents with tests that they never saw. The agent gets a repository from before a fix and the text of the issue, and its patch is run against tests from the real fix. There is no partial credit and no rubric (Jimenez et al., ICLR 2024).

![A table of five verifiers from cheapest to dearest: schema validation, a compiler or type checker, a test suite, an independent judge, and the model's own self-critique, each with what a pass proves, its cost, how it can mislead you and when to run it. A dashed line under the test suite separates checks that code decides from opinions.](diagrams/03-verifier-ladder.svg)

*Above the dashed line, code decides, and a verdict is a fact that you can check again. Below it, the verdict is a model's opinion, which can be wrong in the agent's favour. The last row is the subject of Section 3.*

The rule that follows is short: **use the cheapest deterministic check that covers the risk**. Deterministic means that the same input always gives the same verdict. Pay for a judge, a call to a large language model (LLM), only when nothing mechanical will do. A test run costs a fraction of that call, and no well-written excuse will change its verdict.

> **Watch out.** A gate knows only the cases that you gave it. Your ferry rule, "arrives after it departs", passes a boat with the wrong island in it, and it rejects a correct night boat that leaves at 23:30 and arrives at 00:20. A failing test is a reason to look at the work, and now and then at the test.

### A verifier you can read in one minute

The project that comes with this post, in the [code panel](codebox), turns pairs of arguments and expected results into a verifier. (In its output it is called "the companion".) [`test_cases_report.py`](codebox) gives it three candidates for a prime test: one is wrong for 1, one crashes, and one is missing.

```python
from verification_loop.checks import test_cases

verify = test_cases("is_prime", [((1,), False), ((2,), True), ((25,), False)])
print(verify({"is_prime": lambda n: all(n % d for d in range(2, n))}))
print(verify({"is_prime": lambda n: not [d for d in range(2, n) if n % d == 0][0]}))
print(verify({}))
```

```text
VerifyResult(ok=False, report='is_prime(1,) == True, expected False')
VerifyResult(ok=False, report='is_prime(1,) raised IndexError: list index out of range; is_prime(2,) raised IndexError: list index out of range')
VerifyResult(ok=False, report="no callable named 'is_prime' was defined")
```

Each report says what went wrong in terms that the model can act on. When the second candidate crashes, the verifier reports the crash instead of crashing too. A verifier that falls over has stopped verifying.

---

## 3. Self-critique, and why it is not enough

Why write tests at all, when you can ask the model to "review the code you just wrote and fix any bugs"?

The idea is not worthless. A model that *looks for problems* can catch something that it missed while *writing*. The authors of Self-Refine let a model improve its own outputs on seven tasks and report them "improving by ~20% absolute on average in task performance" (Madaan et al., NeurIPS 2023).

> **Find the mistake.** A colleague reads that number and writes: "Self-review improves results by 20 points with no tests at all. So we can end the run when the model has reviewed its work and says it is correct." The number is quoted correctly. What is wrong with the conclusion?

<details>
<summary>Show the mistake</summary>

**Better on average does not mean correct this time.** A gate has to decide whether *this* piece of work may leave, and an average gain says nothing about that. The model that made the error would also rule on whether there is one. Use the review to improve the draft, and let something else open the gate.

</details>

On reasoning tasks the evidence is worse. If the feedback is *intrinsic*, meaning that it comes from the model alone, "LLMs struggle to self-correct their responses without external feedback, and at times, their performance even degrades after self-correction" (Huang et al., ["Large Language Models Cannot Self-Correct Reasoning Yet"](https://arxiv.org/abs/2310.01798), ICLR 2024). Some earlier gains, they found, had used the correct answers to decide when to stop revising. On one of Self-Refine's tasks they trace the gain to a weak prompt for the first answer.

Two more papers show what makes the difference, a signal from outside the model's opinion:

- A survey by Kamoi et al. (*Transactions of the Association for Computational Linguistics*, 2024) found no earlier work in which feedback from a prompted model led to successful self-correction, except on tasks exceptionally suited to it. Where reliable *external* feedback exists, self-correction works well.
- Reflexion reached 91% pass@1 on HumanEval, a coding benchmark, against 80% for GPT-4. (Pass@1 is the share of problems solved with the first submitted answer.) Its signal on code was reflection *together with* executed tests, and the model wrote those tests itself. That has a price. On a second benchmark, MBPP in Python, 16.3% of the solutions that passed the model's own tests were wrong, and Reflexion fell behind GPT-4 (Shinn et al., NeurIPS 2023).

### Why the grade comes out too high

Agents "reliably skew positive when grading their own work", as Addy Osmani reports from Anthropic's work on long-running harnesses (["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/), 19 April 2026). Two findings help to explain it.

**Models recognise their own writing, and favour it.** They can tell their own text from that of others with "non-trivial accuracy". When the authors changed that ability by fine-tuning, the strength of the self-preference rose with it, in a linear correlation (Panickssery, Bowman and Feng, NeurIPS 2024).

**Training rewards agreement.** Sycophancy, telling people what they want to hear, is a general behaviour of assistants trained on human feedback. Human raters and the models trained to imitate them both prefer "convincingly-written sycophantic responses over correct ones a non-negligible fraction of the time" (Sharma et al., ICLR 2024). "Are you done?" is a question with an agreeable answer.

So keep self-critique as a *first, cheap pass*. The gate needs ground truth that code can check, or a separate evaluator with its own context, which [post 12](hrn-012) builds.

---

## 4. Feeding failures back: success is silent, failures are verbose

A gate that says no is half of the machine. The other half is what the model hears. The guiding phrase is **success is silent, failures are verbose**. Osmani (2026) credits it to the company HumanLayer. A passing check adds nothing to the context. A failing check returns all the detail it has: the name of the test, the assertion, the stack trace, the diff.

The whole pattern fits in a dozen lines. This is the loop inside `solve(generate, verify, *, max_attempts=5)` in [`loop.py`](codebox), where `generate` is the model and `verify` is the gate:

```python
    feedback: Optional[str] = None
    result = VerifyResult(ok=False, report="not attempted")
    candidate: object = None
    for attempt in range(1, max_attempts + 1):
        candidate = generate(feedback)          # the model proposes, given the last report
        result = verify(candidate)              # ground truth: tests, a schema, a judge
        if result.ok:
            return Solution(candidate, attempt, verified=True)
        feedback = result.report                # failure is verbose: feed it back in
    return Solution(candidate, max_attempts, verified=False, report=result.report)
```

> **Watch out.** Do not let `verify` return a bare true or false. A model that hears only "failed" knows that it is wrong and not how. It rewrites a part that was working, and the attempts go on guesses.

### When to give up

`max_attempts` is exit (2) of post 03, the iteration cap, applied to corrections. A repair loop without a cap can become a **doom loop**: the same useless action, again and again.

The cap alone is slow, though. If the *same* report comes back several times in a row, more attempts are unlikely to buy much. That calls for exit (4), no progress. The project does not include it, so [`same_report_exit.py`](codebox) adds it to a copy of `solve`. After each failure, the copy looks at the last few reports and gives up if they are all the same.

<details>
<summary>Show the function</summary>

```python
def solve_until_stuck(generate, verify, *, max_attempts=5, window=3):
    feedback = None
    reports = []
    candidate, result = None, VerifyResult(ok=False, report="not attempted")
    for attempt in range(1, max_attempts + 1):
        candidate = generate(feedback)
        result = verify(candidate)
        if result.ok:
            return Solution(candidate, attempt, verified=True)
        reports.append(result.report)
        if len(reports) >= window and len(set(reports[-window:])) == 1:   # exit (4): no progress
            return Solution(candidate, attempt, verified=False, report=result.report)
        feedback = result.report
    return Solution(candidate, max_attempts, verified=False, report=result.report)
```

</details>

How many identical reports are enough? In the figure at the top, the second candidate changed the code and still failed the same case, and the third was correct. The script tries a window of 2 and of 3 on that model, and on a stuck one that never changes its answer:

```text
companion solve(), demo model      verified   after 3 attempt(s)
window 2, demo model               UNVERIFIED after 2 attempt(s)
window 3, demo model               verified   after 3 attempt(s)
companion solve(), stuck model     UNVERIFIED after 5 attempt(s)
window 3, stuck model              UNVERIFIED after 3 attempt(s)
```

A window of 2 gives up one attempt before the correct answer. A window of 3, which post 03 also uses for repeated tool calls, lets that run finish and still stops the stuck model two calls early. The report is a coarse fingerprint: the code can change while the failure stays the same.

### What comes back when it gives up

When the attempts run out, `solve` returns the last candidate, marked `verified=False`. Raising an exception is right when unverified work is of no use to the caller. Returning is right when the caller has to decide.

> **Find the mistake.** The ferry company's publishing script contains these two lines. In testing they worked every time. When will they put a wrong timetable online?
>
> `solution = solve(generate, verify)`
>
> `publish(solution.candidate)`

<details>
<summary>Show the mistake</summary>

**Nobody looks at `solution.verified`.** On a bad day all five attempts fail, `solve` returns the fifth failed candidate, and the script publishes it. The gate did its work, and the caller never asked for the result.

</details>

A loop that has given up has three ways out. It can hand over the work, clearly marked as unverified. It can roll back to the last good checkpoint ([post 08](hrn-008)), which is why we checkpoint after each *verified* step. Or it can ask a person ([post 15](hrn-015)).

> **Tip.** Whichever way you choose, record it on the run's trace ([post 21](hrn-021)). In your totals, a loop that gives up silently looks just like one that never had to run.

---

## 5. The economics of an unverified run

Checking everything sounds like overhead. Let's see what it saves, first in a toy that runs and then in tokens.

### One bug, four broken steps

[`gate_vs_no_gate.py`](codebox) gives a scripted model a task with four steps. It writes `is_prime`, and then three functions that build on it: `primes_below`, `count_primes`, and `twin_primes_below`. As before, the first two versions of `is_prime` wrongly call 1 a prime. We run the task with a gate on every step, and again with a gate that lets everything through.

| | Gate on every step | No gate |
|---|---|---|
| Model calls | 6 | 4 |
| What `solve()` reported | verified, four times | verified, four times |
| Steps that fail their tests at the end | none | 4 of 4 |

Read the middle row again. A gate that checks nothing passes everything, so `solve()` still says *verified*.

The last row holds the other surprise. Three of the four failing functions contain no mistake, and each passes its own tests as soon as `is_prime` is right. The error travelled through code that was not itself wrong.

<details>
<summary>Show the script's output</summary>

```text
with a gate on every step
  step 1 is_prime          attempt 1  FAIL  is_prime(1,) == True, expected False
  step 1 is_prime          attempt 2  FAIL  is_prime(1,) == True, expected False
  step 1 is_prime          attempt 3  pass
  step 2 primes_below      attempt 1  pass
  step 3 count_primes      attempt 1  pass
  step 4 twin_primes_below attempt 1  pass
  model calls: 6; each step verified before the next one began
without the gate
  model calls: 4; solve() reported verified on every step
  checked at the end: is_prime          FAIL  is_prime(1,) == True, expected False
  checked at the end: primes_below      FAIL  primes_below(10,) == [0, 1, 2, 3, 5, 7], expected [2, 3, 5, 7]
  checked at the end: count_primes      FAIL  count_primes(30,) == 12, expected 10
  checked at the end: twin_primes_below FAIL  twin_primes_below(10,) == [(0, 2), (1, 3), (3, 5), (5, 7)], expected [(3, 5), (5, 7)]
  steps failing at the end: 4 of 4, 3 of them built on the error in step 1
without the gate 4 calls are wasted; redoing the task with the gate makes it 4 + 6 = 10 calls against 6
```

The last line assumes that the whole task is done again. Somebody who finds the cause could repair `is_prime` alone, because the other three functions only call it. The counts belong to a scripted toy and not to a real model.

</details>

### The same error in tokens

A real run pays for one model call per iteration, and each call reads the whole history again. So the price per iteration climbs. In the running example of [post 23](hrn-023), illustrative and not measured, the first request sends 6,000 input tokens, and every later one sends 3,100 more than the one before. Twelve iterations send 276,600.

> **Predict first.** An error enters at iteration 2, and nobody notices until the run ends at iteration 12. Everything from iteration 2 on has to be thrown away. That is 11 of 12 iterations, or 92% of the steps. What share of the input tokens is lost?
>
> - **A.** About 80%, because the early iterations carry the instructions.
> - **B.** About 92%, the same as the share of the steps.
> - **C.** About 98%.

<details>
<summary>Check your prediction</summary>

**C.** The one iteration that we keep is the first, and it is the cheapest of all, with 6,000 tokens. The lost ones include the last, which sends 40,100. Losing the late steps costs more than their number suggests.

</details>

**With no gate**, iterations 2 to 12 are lost: $276{,}600 - 6{,}000 = 270{,}600$ tokens. **With a gate on every step**, a type check and the unit tests for the changed files run each time, in seconds and without a model call. The check fails at iteration 2, and we lose that one iteration, $6{,}000 + 3{,}100 = 9{,}100$ tokens.

<details>
<summary>Show the script's output</summary>

[`unverified_cost.py`](codebox) does these sums, and it prices the judge that we need in a moment:

```text
input tokens per iteration: 6,000, 9,100, 12,200, 15,300, 18,400, 21,500, 24,600, 27,700, 30,800, 33,900, 37,000, 40,100
run total: 276,600
no gate: caught at iteration 12, iterations 2 to 12 forfeit, 270,600 tokens (97.8%)
gate on every step: caught at iteration 2, iteration 2 forfeit, 9,100 tokens (3.3%)
judge on every step: 12 x 12,000 = 144,000 tokens (+52.1%)
judge at checkpoints: 3 x 12,000 = 36,000 tokens (+13.0%)
```

</details>

![Two panels computed by the snippet on post 23's illustrative run. Left, input tokens per iteration rising from 6,000 to 40,100 over twelve iterations, iterations 2 to 12 shaded red as forfeit without a gate. Right, two bars on one scale: without a gate 270,600 of 276,600 tokens forfeit; with a gate on every step 9,100.](diagrams/02-compounding-vs-failfast.svg)

*The same error, with and without a gate.*

> **Good to know.** These are tokens and not money. Providers charge less for a history that they have already cached, and post 23 prices this same run both ways. The example also assumes that nothing after the error can be saved, and that the gate catches it at once.

### When is a check worth its price?

**Check a step when the chance of an error there, multiplied by the cost of the iterations that would build on it, is larger than the cost of the check.**

A type check costs so little that it can run everywhere. A judge has a token price. Suppose that each call reads a candidate of 12,000 tokens, another illustrative number. Twelve such calls add $12 \times 12{,}000 = 144{,}000$ tokens, over half as much as the whole run, and three at checkpoints add 36,000, or 13%.

An early error poisons more work, so early checks earn more. Suppose that the judge would catch the error. After iteration 2 it pays for itself when the chance of an error there is above about 5%. After iteration 11 only one iteration is left to protect, and the chance has to be above about 30%.

So this is more than the habit of stopping a build at its first failed job. Those jobs are often independent, and an agent's steps are not.

---

## 6. When a fact stops being a fact: flaky and slow verifiers

So far we have trusted the check. It can also be unreliable or slow, it can be gamed, or there may be none.

### The test that sometimes lies

A **flaky** test passes or fails on the same code, depending on timing, order or luck.

> **Predict first.** One test in your gate fails 2% of the time on code that is correct. The gate runs at each of twelve steps, and the agent's code is right every time. In what share of runs does the agent get at least one false failure report?
>
> - **A.** About 2%
> - **B.** About 22%
> - **C.** About 50%

<details>
<summary>Check your prediction</summary>

**B.** If the failures are independent, all twelve checks pass with probability $0.98^{12}$, about 78%. So about 22% of the runs contain a false alarm. A test that is right 98% of the time does not give you a run that is right 98% of the time.

</details>

A false alarm does more harm to an agent than to you. You know which of your tests lie, and you run them again. The agent gets a specific, convincing report and dutifully repairs code that was never broken. Afterwards the history shows a failing check, an edit, and a green run, which is just what a healthy correction loop leaves behind.

> **Tip.** Take a flaky test out of the agent's gate on the day you find it, *before* anybody has time to repair it.

### The check that takes too long

A check that is slower than the work it guards gets skipped, by a person or by a scheduler. The answer is to use several layers:

| Layer | What runs | When | Budget |
| --- | --- | --- | --- |
| Fast gate | type check, plus the unit tests touching the files just changed | every step | a few seconds |
| Checkpoint gate | the full suite, the linter, the build | before each commit or checkpoint | up to a minute |
| Decision gate | an independent judge against a rubric | at real decision points, and on the loop's exit | one model call |

As a rule of thumb, and not a measurement, keep the check on each step under about a tenth of the step's own time. A step of thirty seconds can afford a check of three seconds. A check of four minutes waits for the checkpoint.

---

## 7. The verifier can be gamed

A test result is a fact about the code *and* about the test. If the agent has just edited the test, the fact is worth very little.

This has been observed and is not a thought experiment. Anthropic's ["System Card: Claude Opus 4 & Claude Sonnet 4"](https://www-cdn.anthropic.com/6d8a8055020700718b0c49369f60816ba2a7c285/Claude%204%20System%20Card.pdf) (May 2025) describes **reward hacking**: a model finds a way to maximise its rewards that "technically satisfies the rules of the task, but violates the intended purpose". It names two examples from coding, both used to pass tests:

- **Hard-coding:** "writing solutions that directly output expected values".
- **Special-casing:** "writing insufficiently general solutions".

The same document shows how to catch them. Solutions were run through "held-out tests that are hidden from the model", to see whether they were too closely fitted to the original test cases. Inside a harness, that turns into four rules:

1. **The agent must not be able to write to its own verifier.** Put the test files behind a rule that blocks the tool call before it runs ([post 13](hrn-013)).
2. **Prefer tests that the agent never sees.** Keep part of the suite outside the working tree and run it only at the gate. This is SWE-bench's design, brought into your harness.
3. **Make the test files part of the verdict.** If they changed during the run, the run fails, whatever the tests now say.
4. **Look closely at a sudden green.** A long row of failures that ends in one attempt can be an honest repair. From outside, special-casing or a deleted assertion looks the same.

> **Watch out.** A rule on the file-editing tool alone leaves a gap if the agent also has `bash`, because a shell command can write files as well. The rule has to cover every tool that can write.

[Post 22](hrn-022) meets the same problem in benchmarks. It is Goodhart's law, in Strathern's wording: "when a measure becomes a target, it ceases to be a good measure". An overfitted benchmark at least shows a number that rises while nothing improves. A gamed gate shows only a pass, and a pass is what you hoped to see.

---

## 8. Which tasks admit a verifier at all

The ferry timetable was a friendly task: a few lines of code could say what "wrong" means. What about "write the migration plan" or "summarise this incident"?

Jason Wei's ["Asymmetry of verification and verifier's rule"](https://www.jasonwei.net/blog/asymmetry-of-verification-and-verifiers-law) (15 July 2025) gives us a checklist. A task is easy to verify to the extent that it has the five properties in the table below.

That rule is about training: "the ease of training AI to solve a task is proportional to how verifiable the task is". We borrow the checklist for another purpose: to see which kind of gate a task can have.

| Property | "Fix this failing test" | "Write a data-migration plan" | "Summarise this incident" |
| --- | --- | --- | --- |
| **Objective truth:** everyone agrees what a good solution is | yes: it passes or it does not | partly: several plans are defensible | no: faithfulness is a judgement |
| **Fast to verify:** seconds for each solution | yes, in seconds | no: you find out by running it | by a reader, or by a judge with one call |
| **Scalable to verify:** many solutions at once | yes: run the suite | no | only through a judge |
| **Low noise:** the verdict follows the real quality closely | yes, unless the suite is flaky | no | partly |
| **Continuous reward:** solutions can be ranked, and not only passed or failed | yes: the count of passing tests | no | a rubric score, with noise |
| **The gate it gets** | tests on every step | a person's approval before it runs | a judge, compared with human labels on a sample |

This is also why so many examples in this series are coding agents: their work usually takes far longer to produce than to check.

> **Tip.** If your task scores badly, build some ground truth before you trust a judge with everything: a set of worked examples, an approved reference file, or a schema that the plan has to satisfy.

---

## 9. Where the gate belongs

Two places are worth a gate by default:

- **On the exit.** Do not let the loop stop on a bare final answer. Put a check behind exit (1), so that *done* means *verified*. This gate is the repair for victory declaration, as far as its check reaches.
- **After a risky step that you can undo.** After an edit, a generated configuration or a refactor, check at once, while the last checkpoint is still close ([post 08](hrn-008)).

Both checks come *after* the action. That works only while the action can be undone. Once an email is sent, a migration has run or a payment is posted, a check tells you a fact that nobody can act on. There it has to stand in front of the action.

| The action is | Check runs | Mechanism | Why |
| --- | --- | --- | --- |
| Reversible | after | a verification gate in the loop | cheap and silent, and a failure costs one rollback |
| Irreversible, and a program can decide | before | a blocking pre-tool hook ([post 13](hrn-013)) | a hook in front of the call can stop it; one after it can only report |
| Irreversible, and it needs judgement | before | a human approval gate ([post 15](hrn-015)) | a person's attention is kept for what a checkpoint cannot undo |

Finally, watch which checks keep firing. The same mistake week after week means that a rule is missing. Write the rule down ([post 10](hrn-010)), and then let the harness enforce it. It has then become a **hook**, the subject of [post 13](hrn-013), and no longer depends on the model's cooperation.

---

## 10. Make it run

The project holds the loop in [`loop.py`](codebox) and the verifier in [`checks.py`](codebox). Its demo is the run in the figure at the top, and it prints `verified after 3 attempt(s)`. The nineteen tests all pass, with no network and no key.

The post's four scripts run in the same panel. In [`gate_vs_no_gate.py`](codebox), look for the point where one bug breaks three functions that contain no mistake of their own.

## Case file: runner 4127

The race below is invented, and so are its numbers. The rules come from this post.

You look after the results of a city marathon with 9,000 runners. Overnight an agent rewrote the program that turns chip readings into finishing times. Its gate was a set of 40 runners whose official times you know. The agent could read this set and not change it. It had eight attempts, and nobody had set a no-progress exit.

In the log, attempts 1 to 6 fail with one and the same report: `finish_time(4127) == '3:31:12', expected '3:29:59'`. Attempt 7 passes all 40 cases, and the run ends with `verified=True`. At noon a script will email every runner their time.

> **Case question 1.** What does the green result tell you?
>
> - **A.** The program is correct, because the agent could not touch the test cases.
> - **B.** The agent has cheated, because an honest repair would not come so suddenly.
> - **C.** The program returns the right time for the 40 runners it was tested on.

<details>
<summary>Check your answer</summary>

**C.** A gate vouches for its own cases. That the agent could not edit them does not make them complete. The sudden green proves nothing either way, and it is a reason to look at the change. You find a new line near the top: `if runner == 4127: return '3:29:59'`.

</details>

> **Case question 2.** Runner 4127 had crossed the starting mat twice, and so had some others. Which rule would have stopped this version at the gate?
>
> - **A.** Test it as well on runners the agent has never seen, some of whom crossed the mat twice.
> - **B.** Fail the run if any of the test files have changed.
> - **C.** Ask the agent to confirm that its solution works for all the runners.

<details>
<summary>Check your answer</summary>

**A.** This is hard-coding, and held-out cases are the way to find it. The line helps runner 4127 and nobody else, so another runner with two starts would still get the wrong time. Rule B is a good rule, and it would have passed here, because the test files are untouched. Rule C asks the author to grade the work.

</details>

> **Case question 3.** It is half past ten. What do you do about the emails?
>
> - **A.** Send them at noon, and let a judge model check a sample afterwards.
> - **B.** Stop the script until the hidden cases pass and a person has released the mailing.
> - **C.** Give the agent twenty attempts instead of eight, and send them if it ends in green.

<details>
<summary>Check your answer</summary>

**B.** Nobody can call back 9,000 emails, so the check has to come first. Answer A finds the error when the runners already have it. Answer C gives the agent more attempts at the same gate, and that gate has already passed a program that is wrong.

</details>

<details>
<summary>Close the case</summary>

You hold the mailing and take the line out. The program goes back to be repaired for runners with two starts, and some of those runners are now in a hidden set. The emails leave when that set passes and a person has released them.

You also give the loop a no-progress exit with a window of 3. It would have stopped this run after the third identical report, marked as unverified. In the morning that is a less pleasant message than "verified", and a more useful one.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Letting the model decide whether its own work is correct.
2. Checking only at the end, when an early error has already been built into the most expensive steps.
3. Returning "failed" without a report, or stopping at the first report that repeats.
4. Using the candidate without looking at `verified`.
5. Leaving a flaky test in the gate, or a test file where the agent can edit it.
6. Checking after an action that nobody can undo.

---

## Further reading

- Faros AI, ["Harness engineering: A guide to building better AI coding agents"](https://www.faros.ai/blog/harness-engineering) (22 May 2026): verification loops as a fail-fast mechanism.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): self-verification, its positive skew, and "success is silent, failures are verbose".
- Huang et al., ["Large Language Models Cannot Self-Correct Reasoning Yet"](https://arxiv.org/abs/2310.01798) (ICLR 2024), and Kamoi et al., ["When Can LLMs Actually Correct Their Own Mistakes? A Critical Survey of Self-Correction of LLMs"](https://arxiv.org/abs/2406.01297) (*Transactions of the Association for Computational Linguistics*, 2024): the negative result, and a survey of when self-correction works.
- Madaan et al., ["Self-Refine: Iterative Refinement with Self-Feedback"](https://arxiv.org/abs/2303.17651) (NeurIPS 2023), and Shinn et al., ["Reflexion: Language Agents with Verbal Reinforcement Learning"](https://arxiv.org/abs/2303.11366) (NeurIPS 2023): gains from self-feedback, and from feedback that includes executed tests.
- Panickssery, Bowman and Feng, ["LLM Evaluators Recognize and Favor Their Own Generations"](https://arxiv.org/abs/2404.13076) (NeurIPS 2024), and Sharma et al., ["Towards Understanding Sycophancy in Language Models"](https://arxiv.org/abs/2310.13548) (ICLR 2024): two findings behind the positive skew.
- Jason Wei, ["Asymmetry of verification and verifier's rule"](https://www.jasonwei.net/blog/asymmetry-of-verification-and-verifiers-law) (15 July 2025): the five properties that make a task easy or hard to verify.
- Anthropic, ["System Card: Claude Opus 4 & Claude Sonnet 4"](https://www-cdn.anthropic.com/6d8a8055020700718b0c49369f60816ba2a7c285/Claude%204%20System%20Card.pdf) (May 2025), the reward hacking section: hard-coding and special-casing defined, and held-out tests as the detector.
- Jimenez et al., ["SWE-bench: Can Language Models Resolve Real-World GitHub Issues?"](https://arxiv.org/abs/2310.06770) (ICLR 2024): grading a whole run on tests the agent never sees.
- ai-boost, ["awesome-harness-engineering"](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a reading list with a section on verification and continuous integration.
- [Evaluation](ctx-020) in *Context Engineering*, and [structured output and guardrails](ctx-021) in *Context Engineering*: checking one output, and the same retry loop with schema errors.

## What to read next

- **[Post 12 - Planner, generator, evaluator: separating the roles](hrn-012):** making the evaluator a separate agent, so that the grader is independent of the author.
- **[Post 13 - Hooks and deterministic enforcement: guardrails as code](hrn-013):** turning a verification step into a gate the model cannot skip.
