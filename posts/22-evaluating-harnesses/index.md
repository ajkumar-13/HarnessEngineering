# 22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B

> **TL;DR.** You have changed the harness, and somebody asks whether it is better now. In this post we build the test that can answer: whole runs on a fixed set of tasks, scored by a check that we have checked first. We look at what the public benchmarks measure, compare two harnesses fairly, and follow the winner into production. On the way, a famous score moves although nobody has touched the agent, and a harness that wins the test still has to earn its keep.

![Two panels. Left, an output eval: one prompt, one completion, one score from a rubric or a judge, blind to how the answer was reached. Right, one agent run drawn as five turns of reason, act and observe; a test fails at turn 3 and the run recovers; a verification gate passes before exit (1), completed. A trajectory eval reads the path: turns, tokens, gate fires and the stop reason. An outcome eval reads the world the run left: do the tests pass.](diagrams/01-output-vs-trajectory.svg)

*On the left we score one answer. On the right we score one run: the path it took, and the state it left behind.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Score the world that a run leaves behind,** and not its last message. The path explains the score.
- **A benchmark score belongs to one version of the tasks.** Repairing 28 of 89 tasks in Terminal-Bench raised one agent's score by 12.1 points.
- **Say how many attempts a number assumes.** The same runs give 55% for one attempt, 90% for the best of eight, and 20% for eight successes in a row.
- **Test the grader before the agent.** Doing nothing must fail, the known solution must pass, and wrong solutions made by hand show what still slips through.
- **Compare on the same tasks, with the same model.** In our simulation, sixty tasks usually miss a real gain of 5.4 points. About 312 find it four times in five.
- **Each extra try is another ticket in the lottery.** Test eight useless changes against one baseline, and in 13% of cases at least one looks like a real gain.
- **Production has the last word.** In our invented week, the harness with more accepted work costs 10.9% more per merged pull request.

**Have ten minutes?** Read [Section 5](#5-validating-the-grader-before-trusting-it) for the grader, [Section 8](#8-knowing-when-a-difference-is-real) for the comparison, and [Section 10](#10-production-metrics-the-staged-funnel) for the bill.

</details>

> **Before you start.** An **eval**, short for evaluation, is a repeatable test of a system's quality. [Evaluation](ctx-020) in *Context Engineering* scores single answers. Here we score whole runs.
>
> **Prerequisites:** [Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011), the verification gate, and the verifiers that an eval uses again. [Post 20](hrn-020) explains the 95% interval and the paired comparison.
>
> **Safe to skip?** You can skip this post if you already test a grader before you trust it, choose the number of tasks from the gain that matters to you, and can read a paired interval.
>
> **After reading, you will be able to:**
>
> - Distinguish output evals from trajectory and outcome evals, and pick the eval and its unit from what changed.
> - Read a benchmark score by its grading contract and its metric, choosing between `pass@1`, `pass@k` and `pass^k` for a deployment.
> - Build an internal eval set of fixed tasks and validate its graders with an empty run, an oracle and a re-grade before trusting them.
> - A/B a harness change with the model held fixed, compute the paired difference and its interval, and say whether the result is callable.
> - Size and schedule an eval sweep, and rank production funnel metrics above internal evals and benchmarks to guard against overfit.

---

## 1. Output evals versus trajectory and outcome evals

You want to know which of two umbrellas is better. So you take each of them for a walk, on a sunny afternoon, and both keep you perfectly dry. Your report says "100% against 100%". Every number in it is correct, and it tells you nothing about umbrellas.

A fair test needs rain, the *same* rain for both, and more than one shower. Afterwards you feel your coat, and you do not ask the umbrella how it went. Those four demands carry this whole post, and harness tests fail on each of them.

Let's start with the coat. An **output eval** takes one prompt, gets one answer and scores it, by exact match, a rubric or a model as judge. It is cheap, and it is the right tool for tuning a prompt.

A run is more than an answer. It calls the model many times, executes commands, edits files and passes or fails gates ([post 03](hrn-003)). Its last message does not show whether it recovered from a failed test or went in circles. So we look at two other things:

- A **trajectory eval** scores what happened during the run: turns, tokens, which gates fired, and why the loop stopped.
- An **outcome eval** scores the end state: do the tests pass, does the code build, can the pull request (PR) be merged?

The outcome gives the verdict, because it is what the user wanted. The trajectory explains it. An outcome eval often uses the same check as the gate of [post 11](hrn-011). The gate sits *inside* the run and decides whether it may stop, and the eval stands outside and grades what is there at the end.

What you changed decides which test you need:

| What changed | Which eval | What you score | When |
|---|---|---|---|
| The wording of a prompt | Output eval | one answer, by rubric or judge | every commit |
| A tool's schema | Part of your own task set | one run, plus schema validation ([post 06](hrn-006)) | every PR |
| A part of the harness | Paired A/B test (Section 7) | the same tasks under both versions | PRs that touch the loop |
| The model version | The whole frozen set | several runs per task | every upgrade |
| Nothing: live traffic | The production funnel (Section 10) | merged, reverted and reworked pieces of work | all the time |

---

## 2. Agentic benchmarks: Terminal-Bench, SWE-bench and kin

Public benchmarks for agents are outcome evals at scale. Each task is a real job with a check that code decides, and only a finished job scores.

### SWE-bench: fix it, and break nothing

**SWE-bench** is the best-known one for code ([Jimenez et al., ICLR 2024](https://arxiv.org/abs/2310.06770)). The agent gets the text of a real GitHub issue and the repository as it was before the fix, and it must produce a patch. Two groups of tests decide. Every **FAIL_TO_PASS** test, broken before, must now pass, *and* every **PASS_TO_PASS** test must still pass. So a patch that repairs five things and breaks three scores nothing.

The benchmark was cut anew several times, and each cut answers a weakness of an earlier one:

| Variant | Size | Why it was made |
|---|---|---|
| SWE-bench | 2,294 tasks from 12 Python repositories | the original |
| SWE-bench Lite | 300 tasks | cheaper to run |
| [SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/) (13 August 2024) | 500 tasks, screened by engineers | some issues said too little, and some tests asked too much |
| [SWE-Bench Pro](https://arxiv.org/abs/2509.16941) (Deng, Da, Pan et al., 2025) | 1,865 tasks from 41 repositories | longer jobs, and parts that are not public |

Then the graders were graded. On [23 February 2026](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) OpenAI wrote of Verified that "we have stopped reporting SWE-bench Verified scores". It had audited 138 tasks that its model o3 did not solve consistently, and "59.4% of the 138 problems contained material issues in test design and/or problem description".

It also saw signs that models had met tasks before: GPT-5.2 used its knowledge of Django's release notes to supply a parameter that the task did not clearly ask for.

OpenAI recommended SWE-Bench Pro instead. On [8 July 2026](https://openai.com/index/separating-signal-from-noise-coding-evaluations/) it took that back, after estimating that about 30% of the 731 public Pro tasks are broken too.

### Terminal-Bench: a score has a version

**Terminal-Bench** tests work on the command line, and this series uses it most. It comes from Stanford University and the Laude Institute, and its runs go through a framework called "Harbor", which starts each task in its own environment. Version 2.0 (7 November 2025) has 89 tasks, each with a solution written by a person and tests for the final state ([Merrill et al., 2026](https://arxiv.org/abs/2601.11868)). Each row of its leaderboard names a model *and* an agent. Read as a ranking of models, it hides half of every row.

> **Predict first.** In May 2026 the makers repaired 28 of the 89 tasks. Some instructions did not match their tests, some time or memory limits were too tight, and some downloads had changed. They ran the same pairs of agent and model on the old and the new version. How much did the score of Claude Code with Opus 4.6 change?
>
> - **A.** By about 1 point, because the repairs help some tasks and hurt others.
> - **B.** By about 5 points.
> - **C.** By about 12 points.

<details>
<summary>Check your prediction</summary>

**C.** It rose from 58.0% to 70.1%, or 12.1 points ([Terminal-Bench 2.1](https://www.tbench.ai/news/terminal-bench-2-1), 6 May 2026). That is the largest change of 14 pairs. Twelve of them gained, and two lost less than a point. So a part of the old score had measured the tasks, and not the agent.

</details>

Keep that number beside the best-known harness result, from [post 04](hrn-004). LangChain moved its agent from 52.8% to 66.5% on Terminal-Bench 2.0, a gain of 13.7 points, and kept the model fixed ([Trivedy, 2026](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering)). On 89 tasks, that is about 47 solved jobs against 59. Both scores belong to the same version, and post 04 grades the result firm. But the team tuned on these same 89 tasks. And even within one version, faulty tasks can pick the winner: with Opus 4.6, Claude Code trailed the harness Terminus 2 on version 2.0, by 58.0% to 62.9%, and led it on 2.1, by 70.1% to 63.8%.

SWE-agent's 18.0% on SWE-bench Lite, against 11.0% for an agent with a plain shell and the same GPT-4 Turbo, is of the same kind and graded controlled ([Yang et al., NeurIPS 2024](https://arxiv.org/abs/2405.15793)).

> **Watch out.** Write the version beside every score. Terminal-Bench 3.0 (30 July 2026) started a new set of 74 tasks. [Version 4.0](https://www.tbench.ai/news/terminal-bench-4-0) (28 August) removed 8 of them and repaired 19. [Version 4.1](https://www.tbench.ai/news/terminal-bench-4-1) (9 November) repaired the graders: 89 runs had wrongly failed, and 45 had wrongly passed. It is current on 24 December 2026.

So what is a public benchmark good for? It shows roughly where you stand in the field. But everybody can tune on it, and its tasks are probably not yours. For a decision about your harness, you need a set of your own.

---

## 3. `pass@1`, `pass@k`, `pass^k`: what the number promises

Agents are not repeatable, so one task can succeed today and fail tomorrow. How you count that decides what your number says.

| Metric | The chance that | Use it when |
|---|---|---|
| `pass@1` | one attempt solves the task | the user gets whatever the first run produces |
| `pass@k` | *at least one* of $k$ attempts solves it | the harness really makes $k$ attempts, and something picks the good one |
| `pass^k` | *all* $k$ attempts solve it | people come back with the same kind of job, and it has to work every time |

> **Predict first.** Ten tasks are run eight times each. The successes per task are 8, 8, 7, 6, 5, 4, 3, 2, 1 and 0, so `pass@1` is 55%. What is `pass^8`, the chance that all eight attempts at a task succeed, averaged over the tasks?
>
> - **A.** Below 1%, because $0.55^8$ is 0.008.
> - **B.** 20%
> - **C.** 55%, because the average does not change.

<details>
<summary>Check your prediction</summary>

**B.** Two of the ten tasks succeeded all eight times, and that is 20%. Answer A treats all tasks as equally hard. They are not: two of them seem to work every time, and they carry the whole number. Work out the chance for each task first, and take the average afterwards.

</details>

So three honest numbers describe one agent: 55% for one attempt, 90% if eight attempts may be sifted, and 20% if all eight must work. A product page that says 90% has left out the sifting. And the 90% needs a picker that always finds the good attempt. If yours is a test that lets bad work through, you get less.

`pass^k` comes from τ-bench ([Yao et al., 2024](https://arxiv.org/abs/2406.12045)). In its 115 retail tasks, `gpt-4o` solved about 61% on one attempt, and under 25% eight times out of eight.

<details>
<summary>Show the formulas and the output</summary>

A task has $c$ successes in $n$ attempts. We want to use all $n$, and not only the first $k$. Of all the ways to choose $k$ attempts, `pass^k` counts those that hold only successes, and `pass@k` those that hold at least one:

- `pass@k` is $1 - \binom{n-c}{k} / \binom{n}{k}$.
- `pass^k` is $\binom{c}{k} / \binom{n}{k}$.

Both are then averaged over the tasks ([Chen et al., 2021](https://arxiv.org/abs/2107.03374); Yao et al., 2024). [`pass_family.py`](codebox) prints them for our ten tasks. The last column is the shortcut of answer A:

```text
10 tasks, 8 trials each, successes per task: [8, 8, 7, 6, 5, 4, 3, 2, 1, 0]
pass@1 = 0.550
  k   pass@k   pass^k   (pass@1)^k
  1   0.550    0.550    0.550
  2   0.700    0.400    0.303
  4   0.820    0.280    0.092
  8   0.900    0.200    0.008
```

</details>

> **Watch out.** These formulas assume that the attempts at one task are independent. That fails when the second attempt finds the files or the error message of the first, or when all eight run in the same bad hour of the provider. Then the attempts share their luck, eight of them tell you less than eight, and `pass@k` promises too much. Give each a clean workspace, and spread them over time.

Make `pass@1` your headline. Put `pass^k` beside it, for the number of times that a user is likely to come back. Quote `pass@k` only together with whatever does the picking.

---

## 4. Building an internal eval harness

Your own set applies the idea of SWE-bench to the jobs that your agent really does. It needs three things, and the next section adds a fourth.

**Tasks that stay put.** Freeze them and give the set a version. Add tasks, but never edit one quietly, or this month's score cannot be compared with last month's. The best source is your own trouble: each trace that showed a real failure ([post 21](hrn-021)) becomes a task, and each failure mode of [post 05](hrn-005) a category to cover.

**Graders that look at the world.** Does the test suite pass? Is the line in the file? Does the service answer? A grader that searches the transcript for "all tests pass" is asking the umbrella.

Keep a model judge for what no program can decide, and use one that did not do the work ([post 12](hrn-012)). It still has weaknesses of its own: it can favour the answer in one position, the longer answer, or its own model's style, and its standard can drift over time ([evaluation](ctx-020) in *Context Engineering*).

**Runs that cannot touch each other.** Each run gets a clean workspace of its own ([post 17](hrn-017), [post 14](hrn-014)). And each task runs several times, with different **seeds**, the starting points of chance.

> **Tip.** Decide early what one row of the results holds: task, seed, version of the harness, version of the model, solved or not, tokens, cost, turns and stop reason. Everything in the rest of this post is computed from those rows, and you cannot add a forgotten column to last month's runs.

---

## 5. Validating the grader before trusting it

A grader is a program too, usually written in a hurry by somebody who was thinking about the agent. Three cheap checks find its worst faults, and none of them calls a model:

- **The empty run.** Hand in nothing. Every task must fail. If one passes, its grader is a sunny afternoon: perhaps the test was green from the start, or it looks for a word that already stands in the file.
- **The oracle.** Hand in the known good solution. Every task must pass. If one fails, the task is broken and not hard, and you would blame the agent for it. SWE-bench does this too: a task got in only if the real fix turned at least one failing test green.
- **The re-grade.** Grade the same work twice. If the verdicts differ, take the task out until it is repaired.

[`grader_check.py`](codebox) runs them over six small tasks. Three have a faulty grader on purpose:

```python
def validate(task_set):
    bad = []
    for task in task_set:
        if task.grade(EMPTY_RUN):
            bad.append((task.id, "passes without the work being done"))
        if not task.grade(task.reference):
            bad.append((task.id, "the known-good solution fails its own grader"))
        if task.grade(task.reference) != task.grade(task.reference):
            bad.append((task.id, "disagrees with itself on an unchanged workspace"))
    return bad
```

It finds all three. But two grades find only a very flaky test. One that fails 2% of the time agrees with itself in 96% of such pairs, so repeat the re-grade while the set is in use.

> **Find the mistake.** One of the three tasks that survive is `set-port`: change the port in `app.ini` from 8000 to 9000. Its grader checks whether the text `port = 9000` stands in the file. The empty run fails, the oracle passes, and the verdict never changes. Which wrong solution gets through?

<details>
<summary>Show the mistake</summary>

**One that adds the new line and leaves the old one behind it.** The file then says `port = 9000` and after it `port = 8000`. The text is there, and our app reads the last line, so it still runs on 8000. A commented-out line would pass as well. In the other direction, `port=9000` without spaces is correct, and the grader rejects it. The three checks show that a grader is not absurd. They do not show that it is strict enough.

</details>

For that you need solutions that a person has labelled as right or wrong. The script holds twelve of them for the three surviving tasks. Of six wrong ones, three pass. Of six right ones, one fails.

<details>
<summary>Show the script's output</summary>

```text
validating 6 tasks with an empty run, the reference solution and a re-grade
  BadTask mention-harness: passes without the work being done
  BadTask bump-patch: the known-good solution fails its own grader
  BadTask summarise-log: disagrees with itself on an unchanged workspace
sound: set-port, add-slugify, rename-flag
12 hand-labelled candidates on the sound tasks: 6 right, 6 wrong
false passes 3 of 6 wrong candidates; false fails 1 of 6 right ones
```

The other two false passes are a function that returns `"hello-world"` for every input, and a flag with a wrong name that contains the right one.

</details>

Weak graders reach famous places too. UTBoost added tests to SWE-bench and repaired the program that reads the test logs. It found 345 wrong patches that had been counted as solved. That changed the rank of 18 of 44 agents on Lite and of 11 of 45 on Verified ([Yu et al., ACL 2025](https://arxiv.org/abs/2506.09289)).

> **Watch out.** Our script runs the candidate's code inside the grader's own process and without a time limit. Do not copy that. Code that hangs looks like a failed agent, and code that misbehaves could change the verdict. Since version 4.1, the graders of Terminal-Bench run the agent's code "as an untrusted user in a separate process". Give every grader a limit on time and memory, and record "the grader broke" as a result of its own.

---

## 6. Sizing the set and scheduling the runs

Now the bill. Take the run with twelve turns from [post 03](hrn-003). It sends 276,600 input tokens. At $3 per million, the price of Claude Sonnet 4.6, that is $0.83. Four minutes per run, and 20 runs side by side, are illustrative. [`sweep_plan.py`](codebox) prices four schedules:

```text
one run: 276,600 input tokens at $3.00 per million = $0.83
cadence                             runs  machine-hours  wall-clock at 20-way  input spend
every harness diff: smoke subset       30            2.0                8 min       $24.89
nightly and every model upgrade       360           24.0               72 min      $298.73
at release: held-out split             90            6.0               20 min       $74.68
sized to call a 5.4-point lift      1,872          124.8              376 min    $1,553.39
```

The second row is 60 tasks, times three seeds, times two versions of the harness: 360 runs. This counts input only, at the full price. Output adds to it, cached input takes something off, and [post 23](hrn-023) prices the whole run.

Nobody pays the last row for every small change, so the sweep gets a rhythm. A few tasks run on every change, to see whether anything is badly broken. The full set runs at night. A **held-out** set, which nobody tunes on, runs only at a release (Section 11).

The last row is what it costs to find an improvement of 5.4 points, and many real improvements are smaller. Where does the number come from?

---

## 7. A/B-testing a harness change

It comes from an experiment. In an **A/B test** you change one thing, keep everything else, and run both versions on the same tasks. For us the one thing is a part of the harness: a hook, a tool, a stop condition. The model stays fixed, by its exact version and not by an alias that may point elsewhere tomorrow. If model and harness change together, you learn nothing about either.

[Post 20](hrn-020) ran such a test on 20 tasks and could not tell which harness was better. Here we use 60 tasks with three seeds each. [`ab_runner.py`](codebox) plays both harnesses with stand-ins:

- **Harness A** attempts each task once.
- **Harness B** adds a verification gate. It catches three wrong results in ten and then allows one more attempt.

Since we built B, we know what no real team knows: it is truly better, by 5.4 points on average.

<details>
<summary>Show the runner</summary>

```python
def run(p, config, rng):
    """One run of a task under one harness config, with the model held fixed: (resolved, input tokens)."""
    ok, tokens = rng.random() < p, ATTEMPT
    if config["verify_gate"]:
        tokens += GATE
        if not ok and rng.random() < CATCH:      # the gate catches a wrong result: one more attempt
            ok, tokens = rng.random() < p, tokens + ATTEMPT
    return ok, tokens


# A/B two harness configs on one fixed task set, every task once per seed, the model held fixed.
def ab(tasks, seeds, salt="sweep-1"):
    rows = []
    for t, p in enumerate(tasks):                        # fixed, versioned, never edited
        row = {}
        for name, config in CONFIGS.items():
            runs = [run(p, config, random.Random(f"{salt}|{t}|{s}|{name}")) for s in range(seeds)]
            row[name] = (sum(ok for ok, _ in runs), sum(tokens for _, tokens in runs))
        rows.append(row)                                 # resolved of `seeds`, and tokens, per arm
    return rows
```

In a real runner, `run` starts your agent and then the task's grader.

</details>

| | Solved | Input cost per solved task | Tasks where it did better |
|---|---|---|---|
| Harness A | 84 of 180 runs (46.7%) | $1.78 | 12 |
| Harness B | 96 of 180 runs (53.3%) | $1.88 | 23 |

In the other 25 tasks they are level. Read the tasks one by one, and not only the totals. "Two points better" can mean two small wins, or five repairs and three new faults, and only the rows tell you which.

The same test works with the roles swapped. Before you move to a new model, keep the harness and run the frozen set on both models. A new version may format its tool calls differently or stop earlier, and a test of single answers will probably miss that. Let a gate enforce the rule, so that nobody has to remember it ([post 13](hrn-013)).

---

## 8. Knowing when a difference is real

B is 6.7 points ahead. The scripts and the figure call this lead the **lift**. Is it B, or is it luck?

We ask as in post 20. For each task we take B's share of solved runs minus A's, and we compute the average and a 95% interval from those 60 differences. This is the **paired** comparison: both umbrellas in the same rain. We say that a result is **callable** when the interval does not contain zero.

```python
def paired(rows, seeds):
    """The per-task paired differences, B minus A, and the mean lift with its 95% t interval."""
    d = [(r["B"][0] - r["A"][0]) / seeds for r in rows]
    lift, se = statistics.mean(d), statistics.stdev(d) / math.sqrt(len(d))
    half = t95(len(d) - 1) * se
    return d, lift, lift - half, lift + half
```

![Two panels computed by the post's scripts, illustrative. Left, sixty tasks binned by B's resolved fraction minus A's over three seeds, from minus one to plus one: 25 ties, 23 favour B and 12 favour A. Right, the measured lift of 6.7 points with its paired 95 percent interval from minus 2.1 to plus 15.5, crossing zero, the wider interval with runs treated as independent, and the true lift of 5.4 points; below, bars for how often 2,000 fresh experiments call the lift: 21 percent at 60 tasks, 80 percent at 312.](diagrams/02-paired-lift.svg)

*The gain is real, because we built it in. These sixty tasks cannot show it.*

The interval runs from −2.1 to +15.5 points. It contains zero, so this experiment does not decide. That does not make B useless: the same interval also contains a gain of 15 points.

<details>
<summary>Show the script's output, and two more ways to ask</summary>

```text
60 tasks x 3 seeds = 180 runs per arm; the model is held fixed
arm  resolved   rate   input tokens/run  cost/resolved
  A   84/180   46.7%           276,600  $1.78
  B   96/180   53.3%           335,017  $1.88
B-only wins 23, A-only wins 12, ties 25; sign test p = 0.09
measured lift +6.7 points; standard error 5.3 points with runs as independent, 4.4 paired by task
95% interval on the paired lift: -2.1 to +15.5 points (bootstrap -1.7 to +15.0)
true lift, from the stand-ins' definition: +5.4 points
verdict: not callable
sizing: detecting the true lift four times in five takes about 312 tasks at 3 seeds
called in B's favour over 200 fresh experiments: 60 tasks 26%, 312 tasks 81%
unpaired, 50 different tasks per arm near 50%: 95% interval +/- 19.6 points
one seed, 60 tasks, B-only 8 against A-only 4: lift +6.7 points, sign test p = 0.388; split 10 to 2: p = 0.039
```

The **sign test** looks only at the tasks where one side did better, here 23 against 12, and asks how often a fair coin would split them so unevenly. The function `sign_test` sums up those chances. The **bootstrap** draws 60 tasks from our 60 again and again, with repetition, and looks at how the average moves.

The number of tasks comes from $n = ((1.96 + 0.84)\,s_d / \Delta)^2$. Here $s_d$ is the standard deviation of the differences per task, and $\Delta$ is the gain that you want to find four times in five.

</details>

### What pairing buys

Count the 360 runs as if they had nothing to do with each other, and the standard error, the typical error of the average, is 5.3 points. Paired by task, it is 4.4. Some tasks are hard for both harnesses, and the subtraction takes that out. What stays is the luck of the single runs.

Without pairing, it gets worse. Give each harness 50 *different* tasks, with one run each and about half of them solved, and the interval is $\pm 1.96 \times \sqrt{2 \times 0.25 / 50}$, or 19.6 points to each side. Few harness changes would ever show up in that. Miller's guide to error bars says the same: "We therefore recommend using the paired version of the standard error estimate wherever practicable" ([Miller, 2024](https://arxiv.org/abs/2411.00640)).

> **Watch out.** Tasks can come in families. Ten tasks from one repository tend to succeed and fail together. Miller shows a real benchmark on which "clustered standard errors can be over 3X larger than naive standard errors". If your families are about equal in size, compute one difference per family. Otherwise use Miller's clustered standard error.

And beware of the version that gets shipped. Take 60 tasks, one run each: B alone solves 8, A alone solves 4. That is again a gain of 6.7 points, and a fair coin splits twelve at least as unevenly about two times in five ($p = 0.388$). At 10 against 2 it would be $p = 0.039$.

### More tasks, or more seeds?

Post 20 showed that small experiments miss most real gains, and that a sample size taken from a single experiment is not to be trusted. So we check the 312 as well. [`ab_design.py`](codebox) repeats each experiment 2,000 times:

| Tasks × seeds | Runs | B called better | Gate helps only 3 tasks in 10 |
|---|---|---|---|
| 60 × 3 | 360 | 21% | 21% |
| 180 × 1 | 360 | 24% | 22% |
| 20 × 9 | 360 | 20% | 15% |
| 60 × 10 | 1,200 | 58% | 51% |
| 312 × 3 | 1,872 | 80% | 78% |

This time the 312 holds. The first three rows cost the same and find about the same, as long as the gate helps everywhere. In the last column it helps some tasks a lot and the others not at all, which is closer to real life. There, few tasks with many seeds do worst.

> **Tip.** If you have to choose, buy tasks before seeds. New tasks also show you more kinds of work. Keep a few seeds, because without them you cannot compute `pass^k`.

<details>
<summary>Show the script's output</summary>

```text
2000 experiments per row; B is truly better by about 5.4 points
tasks  seeds  runs  B called better  lift when called  B called, if it helps 3 tasks in 10
   60      3   360              21%             +11.3                                  21%
  180      1   360              24%             +11.3                                  22%
   20      9   360              20%             +11.0                                  15%
   60     10  1200              58%              +7.0                                  51%
  312      3  1872              80%              +6.2                                  78%
useless changes tried: 1; at least one is called better in 2% of 6000 rounds
useless changes tried: 8; at least one is called better in 13% of 6000 rounds
```

`ab_runner.py` repeats its experiment only 200 times and so prints slightly different shares, 26% and 81%. Section 11 uses the last two lines.

</details>

So report the gain, the interval, and on how many tasks each side did better. If the set is too small for the gain that you hope for, say so *before* the first run.

---

## 9. Reading the trajectory, not only the outcome

The outcome says *whether* the harness got better. It does not say *why*, and your next change depends on that. The spans of [post 21](hrn-021) already hold the answer. Put six numbers beside the score:

- **Turns until solved,** as a distribution. A gate that solves the same tasks in nine turns instead of fourteen is an improvement that the score cannot see.
- **Tokens per solved task.** This goes into the bill.
- **The rate of failed tool calls.** If it rises, look at the tool's schema first ([post 06](hrn-006)).
- **Repeated identical calls.** These are the mark of a doom loop ([post 05](hrn-005)).
- **How often each gate fires.** One that never fires may be protecting nothing. One that fires all the time points to a fault elsewhere.
- **The stop reasons:** exit (1) `completed`, (2) `max_iters`, (3) `budget`, (4) `no_progress`, and `error` for a crash. Their shares can shift while the score stands still.

> **Watch out.** Do not turn any of these into a target. An agent uses fewer steps if it gives up sooner, and fewer tokens if it does not read the file. No gate ever fires once you have removed them all.

---

## 10. Production metrics: the staged funnel

So far everything was rehearsal. Once the harness is live, other numbers count. [Faros AI's guide](https://www.faros.ai/blog/harness-engineering) (22 May 2026) lists many. We take three:

- **First-pass success:** "How often the agent solves a real implementation task on the first try".
- **Defect escape:** "How often bugs trace back to agent work". We count the share of accepted work that is later reverted. That is too low, because some bugs are repaired without a revert.
- **Dollars per merged PR:** "What each shipped PR costs in AI fees". We count only PRs that *stay* merged.

You probably have the data for the third already. The first two need a link from each agent session to its PR, "the hardest piece of infrastructure to build", as Faros says. We add one thing, the time of people, at $120 an hour. It takes 15 minutes to review an accepted result, 5 to turn one down, and 45 to redo one that was reverted.

> **Predict first.** One invented week, 200 runs for each harness. B checks its work harder, so its model bill is $510 against A's $170. Of B's runs, 132 are accepted and 14 of those are later reverted. For A it is 118 and 9. Which harness is cheaper per PR that stays merged?
>
> - **A.** Harness A
> - **B.** Harness B, because its nine extra PRs spread the costs.
> - **C.** They are about equal, because people cost far more than the model.

<details>
<summary>Check your prediction</summary>

**A.** At $48.99 against $54.32, B is 10.9% dearer. People do cost far more than the model, and B needs more of their time as well: 14 more results to review and five more to redo. In this week, B's checks let more through that only looks right. B's nine extra PRs cost $118.89 each.

</details>

| One week, illustrative | Harness A | Harness B (heavier verification) |
|---|---|---|
| Runs attempted | 200 | 200 |
| Accepted without rework | 118 (59% first-pass) | 132 (66% first-pass) |
| Later reverted | 9 (7.6% escape) | 14 (10.6% escape) |
| Net shipped | 109 | 118 |
| Model spend, at $0.85 and $2.55 a run | $170 | $510 |
| Human review and rework | $5,170 | $5,900 |
| **Dollars per merged PR** | **$48.99** | **$54.32** |

![Three stages narrowing from runs attempted to results accepted to work shipped, with a purple gate between each, human review and the later revert, and one illustrative week of counts for two harnesses: A 200, 118 and 109; B 200, 132 and 118. Each gate carries its metric: first-pass success 59 against 66 percent, defect escape 7.6 against 10.6 percent. Dollars per merged pull request, model spend plus human time, close the funnel: A 48.99, B 54.32.](diagrams/03-production-funnel.svg)

*Each stage filters what the one before let through, so each rate is a share of the stage before it.*

What if B's work were reverted no more often than A's? [`funnel.py`](codebox) tries it: ten reverts instead of fourteen, and $49.59 per PR. So the tripled model bill alone eats up a lead of seven points.

This is why defect escape belongs in the table. The easiest way to get more work accepted is work that *looks* right, and only the reverts show the difference. They come late, though. Wait some weeks before you count them.

> **Watch out.** Judge the week by Section 8, too. The two harnesses worked on different tasks, and with 200 runs each, a lead of seven points has an interval of about ±9.5. One such week is a reason to look closer and not a verdict.

An A/B test predicts, and the funnel tells you whether the prediction came true and was worth its price. If they disagree over a longer time, trust the funnel, and look for the kind of work that your task set is missing.

---

## 11. Guarding against benchmark overfit

You tune the harness, run the set, and tune again. After ten rounds the score is up by eight points. How much of that is a better harness, and how much is a harness that knows these 60 tasks?

[Post 11](hrn-011) quoted Goodhart's law, in Strathern's wording: "when a measure becomes a target, it ceases to be a good measure" ([Strathern, 1997](https://doi.org/10.1017/S1062798700002660), after Goodhart, 1975). The trouble is that it happens quietly. The number goes on rising.

> **Find the mistake.** A colleague tries eight changes to the harness and tests each on the 60 tasks, against the same baseline. Seven are not callable. The eighth has an interval from +0.4 to +17 points. "Properly paired, and callable," the colleague writes. "We ship number eight."

<details>
<summary>Show the mistake</summary>

**Eight tickets, one prize.** A useless change is called better in only about 2% of such tests, and worse about as often. If you try eight useless ones, at least one is called better in 13% of cases, as `ab_design.py` shows. And even if number eight is good, the winner of a contest usually looks better than it is. Run number eight once more, on tasks that none of the eight has seen.

</details>

That is the job of the **held-out set**. You tune on the development set, touch the other one rarely, and report both. If the first keeps rising and the second does not follow, you are fitting the harness to the tasks. Three habits keep it honest:

- **A task that somebody has studied is used up.** Whoever reads why the harness failed on it will tune for it, on purpose or not. Move it to the development set and put a fresh one in its place. The score may drop when you do.
- **Draw the gap over time.** A gap that widens round after round says more than any single one.
- **Keep part of it out of sight.** Of SWE-Bench Pro's 41 repositories, 11 are public. Twelve are held out, and 18 belong to companies. That protects against leaks and not against broken tasks, as Section 2 showed.

Harnesses can know the answers more directly, too. In [April 2026](https://www.tbench.ai/news/leaderboard-integrity-update), Terminal-Bench removed two submissions. One agent carried encrypted solutions in its program. Another had uploaded the folder with the tests at the start, which its maker called an accident.

So give the numbers a rank and do not average them. What happens in production counts more than your own set, and your own set counts more than a public benchmark. And give the set an owner by name. A set that belongs to nobody slowly stops looking like your work, and no alarm goes off.

---

## 12. Make it run

Six scripts stand in the [code panel](codebox), and none of them calls a model. In [`ab_runner.py`](codebox), read the line with the 23 and 12 wins before the verdict. [`ab_design.py`](codebox) takes about ten seconds, because it runs the experiment thousands of times.

## Case file: the oldest player begins

The publisher, the games and the numbers are invented. The rules come from this post.

You work for a publisher of board games. An agent turns old rule booklets into clear new ones, and a colleague has built a new harness for it. The test set has 64 tasks: the booklets of 16 games, each in four languages. The grader is a program. It checks that every part in the box is named in the right number, that every "see page 5" leads to the right place, and that the booklet has at most eight pages. The empty run and the oracle behave as they should.

The report says: "Old harness in March: 33 of 64. New harness in December: 49 of 64. That is 25 points."

> **Case question 1.** In between, the model was replaced by its successor. What do you do first?
>
> - **A.** Accept the report, because both harnesses had the same 64 tasks.
> - **B.** Run the new harness five more times, to be sure of the 49.
> - **C.** Run the old harness again, with today's model.

<details>
<summary>Check your answer</summary>

**C.** Two things changed at once, and the report gives all the credit to one of them. You need both harnesses on one model. More runs of the new harness make the 49 more certain and say nothing about where it comes from.

</details>

With today's model, the old harness solves 39. That leaves ten booklets, or 15.6 points. The colleague computes a paired interval from the 64 differences and gets +4.5 to +26.7. Callable.

Then you sort the rows by game. In 11 of the 16 games, the two harnesses do equally well. In two games the new one wins all four languages, in one it wins three, and in one a single language. In another it loses two.

> **Case question 2.** What does that do to the interval?
>
> - **A.** It gets wider, because the four languages of a game stand and fall together.
> - **B.** Nothing, because 64 tasks are 64 tasks.
> - **C.** It gets narrower, because the games with a tie drop out.

<details>
<summary>Check your answer</summary>

**A.** The languages of one game are a family. If the harness has understood the old booklet, it usually gets all four right. Take one difference per game, and the interval goes from −6.1 to +37.3. It contains zero. Five games out of sixteen carry the whole result, and that is thin.

</details>

Meanwhile, an editor reads one of the 49 solved booklets. It is short and clear, all 36 cards are there, and every page reference works. The old rules said that the youngest player begins. The new ones say the oldest.

> **Case question 3.** What do you do about the grader first?
>
> - **A.** Run every booklet with five seeds, so that such slips average out.
> - **B.** Take 20 correct booklets, let the editor change one rule in each, and count how many still pass.
> - **C.** Ask a model whether each booklet reads like a good set of rules.

<details>
<summary>Check your answer</summary>

**B.** You have found one wrong booklet that passes, and you need to know how common that is. Booklets with a planted fault measure it. More seeds repeat the same blind check more often. And a booklet with a wrong rule can read beautifully, so the question in C is the wrong one, whoever answers it.

</details>

<details>
<summary>Close the case</summary>

Nineteen of the 20 spoiled booklets pass. The grader has been checking boxes, pages and cards, and hardly ever the rules. Both harnesses were measured with it, so neither 39 nor 49 says how many booklets are right.

The editor now writes a list of ten facts for each game: who begins, how many cards you draw, when it ends. What code can compare, code compares. For the rest a model judges one fact at a time, and its verdicts are checked against the editor's on a sample. The next set gets more games, and not more languages.

Until then the new harness may write the drafts. That is cheap and easy to undo, because an editor reads every booklet before it is printed. The report to the management has one sentence: "We do not know yet which one is better, and now we know why."

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Scoring the agent's last message instead of what it left behind.
2. Comparing scores from two versions of a benchmark, or quoting the best of eight attempts for a product that makes one.
3. Trusting a grader that has never seen a wrong solution.
4. Changing the model and the harness together.
5. Calling a winner from few tasks, from tasks of one family, or from the best of many tries.
6. Counting solved tasks without the bill, the reviews and the reverts.

---

## Further reading

- C. E. Jimenez, J. Yang, et al., ["SWE-bench: Can Language Models Resolve Real-World GitHub Issues?"](https://arxiv.org/abs/2310.06770) (ICLR 2024): the two groups of tests, and how the tasks were filtered.
- OpenAI, ["Introducing SWE-bench Verified"](https://openai.com/index/introducing-swe-bench-verified/) (13 August 2024), ["Why SWE-bench Verified no longer measures frontier coding capabilities"](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) (23 February 2026) and ["Separating signal from noise in coding evaluations"](https://openai.com/index/separating-signal-from-noise-coding-evaluations/) (8 July 2026): the life of a benchmark, in three acts.
- X. Deng, J. Da, E. Pan, et al., ["SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks?"](https://arxiv.org/abs/2509.16941) (2025): public, held-out and commercial parts.
- B. Yu, Y. Zhu, P. He, D. Kang, ["UTBoost: Rigorous Evaluation of Coding Agents on SWE-Bench"](https://arxiv.org/abs/2506.09289) (ACL 2025): what weak tests do to a leaderboard.
- M. A. Merrill et al., ["Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces"](https://arxiv.org/abs/2601.11868) (2026), and the [current leaderboard](https://www.tbench.ai/).
- S. Yao, N. Shinn, P. Razavi, K. Narasimhan, ["τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains"](https://arxiv.org/abs/2406.12045) (2024), and M. Chen et al., ["Evaluating Large Language Models Trained on Code"](https://arxiv.org/abs/2107.03374) (2021): `pass^k` and `pass@k`.
- E. Miller, ["Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations"](https://arxiv.org/abs/2411.00640) (2024): pairing, families of tasks, and sample sizes.
- V. Trivedy, ["Improving Deep Agents with harness engineering"](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) (LangChain blog, 17 February 2026), and J. Yang, C. E. Jimenez, et al., ["SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering"](https://arxiv.org/abs/2405.15793) (NeurIPS 2024): two harness comparisons with a fixed model.
- Faros AI, ["Harness engineering: A guide to building better AI coding agents"](https://www.faros.ai/blog/harness-engineering) (22 May 2026): the production metrics.
- M. Strathern, ["'Improving ratings': audit in the British University system"](https://doi.org/10.1017/S1062798700002660) (*European Review*, 1997): Goodhart's law in its best-known form.
- [Evaluation](ctx-020) in *Context Engineering*: scoring single answers, and the weaknesses of a judge.

---

## What to read next

- **[Post 23 - The economics of a harness and Harness-as-a-Service](hrn-023):** the dollars per merged PR grow into a full cost model.
- **[Post 26 - Capstone: a long-running, trusted coding-agent harness](hrn-026):** a coding agent, built, traced and compared by the method of this post.
