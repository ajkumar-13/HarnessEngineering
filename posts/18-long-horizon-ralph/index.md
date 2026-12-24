# 18 - Long-horizon and multi-context execution: Ralph loops and context bridging

> **TL;DR.** Some jobs are too big for one context window, however well you look after it. In this post we let a chain of agents finish such a job, each with a fresh window, one task and no memory of the others. This is called a **Ralph loop**, and its best-known form is one line of shell. We work out what all that forgetting costs, and then we try to cheat the program that decides when the work is done, because the obvious trick is not the only one.

![Across the top, four files on disk survive every reset: the spec, which a human writes; the handoff file, rewritten each iteration; the status file, whose pass bits the gate writes; and the git history, one commit per iteration. Below, a fresh process reads them, commits one task and exits, discarding the window; then the driver's gate runs every check. Four purple stops end the loop: every check passing, exit (1); 50 iterations, exit (2); three rounds without a commit, exit (4); and moved spec bytes, `spec_moved`.](diagrams/01-ralph-loop.svg)

*The agent forgets everything between two tasks. The files do not, and a program called the driver decides when to stop.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Start a fresh window for every task.** Keep the spec, the handoff, the pass bits and the git history on disk, and let each new agent read them.
- **Cut the job into steps that a check can judge.** Too large, and the window overflows. Too small, and the agent spends its time finding its way around.
- **Choose the cache lifetime from the longest gap between two calls.** With a slow gate in the gap, the default five-minute cache makes the first call of each iteration 25% dearer than no cache at all.
- **A hash notices a changed spec. It prevents nothing.** Only a lock outside the agent's reach does.
- **The driver's gate decides, and the agent's report does not.** That gate can still be fooled: in our test, a program of two lines passed every check.
- **Test the way a user would.** Nobody is watching, so a weak check is repeated fifty times.
- **Run it in a folder and a sandbox of its own.** A loop without permission prompts can reach whatever its account can reach.

**Have ten minutes?** Read [Section 4](#4-keeping-the-reset-cheap-the-frozen-prefix-and-the-cache-clock) for the bill, [Section 6](#6-who-may-write-to-the-spec) for the spec, and [Section 8](#8-convergence-stopping-and-the-guards-that-enforce-it) for the driver and the cheats.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 09 - Context management inside the loop: compaction, offloading, resets](hrn-009), the ladder of context moves and the reset behind a handoff file.
>
> **Safe to skip?** You can skip this post if you can already drive a build across many fresh contexts, say what a hash of the spec protects and what it does not, price the resets against the prompt cache, and stop such a loop on a gate, a cap, a stale count and a moved spec.
>
> **After reading, you will be able to:**
>
> - Recognise work that has outgrown one context window, and run a Ralph loop: fresh context, written spec, one task, commit, repeat.
> - Size one iteration to one verifiable increment, and price its re-entry tax against the prompt cache's tiers and its clock.
> - Bridge contexts with a read-only spec and a handoff file, and keep the definition of done out of the agent's reach.
> - Enforce convergence with a gate the driver runs, and stop a loop on an iteration cap, a stale-commit count or a moved spec.
> - Design a multi-context build with an initialiser and an end-to-end gate, and plan the review of the commits it leaves.

---

## 1. The question: work that outgrows one window

A town wants a mural on the long wall behind the station: an orchard in spring, forty metres of it. No painter has a month to spare. So every morning a different one comes, paints until the evening, and is never seen again.

It works better than you would expect. The sketch hangs in a glass case by the wall. Under it is a notebook, where yesterday's painter has written what is finished, what comes next, and that the green in the left bucket is the wrong green. The rest of the news is on the wall.

A harness has the same problem when a job is bigger than one context window: a whole application, or a change through hundreds of files. One agent in one long session fills its window, and its work tends to get worse on the way (context rot, see [context failure modes](ctx-006) in *Context Engineering*). Some models also stop early because they believe that the window is nearly full (context anxiety, [post 05](hrn-005)). [Post 09](hrn-009) wipes the window when nothing else helps. Here we wipe it after *every* task, on purpose.

Will larger windows make this unnecessary? They help, but the jobs grow too. METR, a research organisation, measures how long a software task a model completes with 50% reliability, in hours that a human expert would need. In 2025 that length was doubling "approximately every seven months since 2019" ([Kwa et al.](https://arxiv.org/abs/2503.14499)). Its [latest estimate](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) (20 November 2026), on a different and harder set of tasks, is roughly 3.6 months, with a 95% interval from 2.1 to 4.9. This says nothing about windows. The conclusion is ours: people hand over bigger jobs as soon as agents can do them.

> **Good to know.** METR's tasks are "coherent, self-contained units of work" that cannot easily be split into independent pieces. A thousand separate one-hour problems count as a one-hour task, done a thousand times ([METR](https://metr.org/time-horizons/)). A Ralph loop needs the other kind of job, the one that you *can* cut into pieces.

---

## 2. The Ralph loop

A **Ralph loop** gives an agent the same prompt and the same written **spec**, the description of what has to be built, again and again. Each time the agent starts with an empty window, does one task, commits it and exits.

Geoffrey Huntley described it in ["Ralph Wiggum as a 'software engineer'"](https://ghuntley.com/ralph/) (14 July 2025). Ralph Wiggum is the boy in *The Simpsons* who is cheerful, tireless and not very bright. The technique, writes Huntley, "works autonomously in a single repository as a single process that performs one task per loop", and it is "deterministically bad in an undeterministic world". It gets by on persistence. "In its purest form, Ralph is a Bash loop":

```bash
while :; do cat PROMPT.md | claude-code ; done
```

> **Predict first.** You start this line in the evening. At two in the morning, the last item of the spec is finished and works. What happens next?
>
> - **A.** The agent is started again, with the same prompt.
> - **B.** The loop ends, because nothing is left to do.
> - **C.** The loop waits until the spec changes.

<details>
<summary>Check your prediction</summary>

**A.** `while :` means "for ever". The line has no counter, no check and no idea what the spec says. A fresh agent opens a finished project and looks for something to do, and it usually finds something. You pay for that until you wake up.

</details>

Does it work on real jobs? The evidence is thin. Huntley writes that an engineer used it for a contract worth 50,000 dollars, "delivered, MVP, tested + reviewed", for 297 dollars. (MVP is a minimum viable product.) By our grades in [post 04](hrn-004) that is *reported*: one unnamed person, passed on by the author of the technique.

Huntley is frank about the limits, too. You will at times "wake up to a broken codebase". The method suits new projects, "with the expectation you'll get 90% done with it", and for existing code the article says "There's no way in heck". The author also sat there watching the output. For a loop that nobody watches, we have to add something.

> **Watch out.** Claude Code has an official plugin, [`ralph-loop`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop), and it is a different machine. A hook stops the agent from finishing and sends the prompt again "inside your current session". The window is *not* fresh. It ends when the agent prints an agreed phrase, or at a cap that is unlimited by default (checked on 24 December 2026).

### Before you leave it alone

An unattended loop cannot stop and ask you, so people switch the permission prompts off. In Claude Code that is `--dangerously-skip-permissions`. Its [documentation](https://code.claude.com/docs/en/permission-modes) says: "Only use this mode in isolated environments like containers, VMs, or dev containers without internet access".

**Take that literally.** The agent has every right of the account that it runs under, for a whole night. Give it a container or a virtual machine (VM), no credentials that it does not need, and a copy of the repository. [Post 14](hrn-014) shows how, and what still gets through.

---

## 3. Sizing one task, and the re-entry tax

How much should one painter do in a day? Before the first stroke, each of them has to read the notebook, look at the wall and find the brushes. An agent pays the same **re-entry tax** in every iteration, and it has two halves:

- **The frozen half** is the system prompt and the spec. It is the same every time, byte for byte, so a prompt cache can serve it at a fraction of the price.
- **The volatile half** is what has changed: the pass bits, the handoff, the git log, the files for the next task. It is new at each re-entry, so the first call pays for it in full.

This post's script, [`ralph_driver.py`](codebox), builds a toy project in this way. Its frozen prefix is 208 tokens in every iteration, and the volatile half grows from 28 to 137 tokens at re-entry, because there is more history to read each time.

![One iteration's context stacked stable first: PROMPT.md and the spec, bracketed as the frozen prefix of 208 tokens; then the status file, the handoff, the git log and the source, bracketed as volatile, 28 to 137 tokens; then the iteration's own work. Beside it, who should write each file: the prompt and the spec a human, the status file the gate, the handoff and the source the agent, with a note that this is a rule and not a lock.](diagrams/02-inside-one-iteration.svg)

*The part that never changes stands first, where a cache can find it.*

Now the size. If a task is too **large**, it overflows the window, and we are back where we started. If it is too **small**, the agent reads four thousand new tokens (an illustrative number) to change one line, and nearly all its work is finding its way.

A good size is **one verifiable increment**: the smallest change after which the checks can say yes or no. The commit and the gate of [post 11](hrn-011) already use this unit, so loop, history and check agree on what one step is. It is a rule of thumb, and we know of no measurement.

---

## 4. Keeping the reset cheap: the frozen prefix and the cache clock

Fifty iterations read the spec at least fifty times. Two decisions settle whether that hurts.

**The first is the order.** A cache matches a request from the front, up to the first difference ([post 09](hrn-009)). So the system prompt and the spec come first, and everything that changes comes behind them. Put the handoff above the spec, and the spec is stored again in each iteration. *Context Engineering* works this out for a single call in [the economics of context](ctx-005).

**The second is the clock.** A cache entry lives for five minutes. You can pay for an hour instead: storing then costs 2 times the normal input price, and not 1.25 times. Every read starts the clock again, at no extra charge. "The lifetime is measured from the start of the request that writes or reads the cache entry, not from the end of its response" ([Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)).

Inside an iteration, the calls usually follow each other within seconds. The dangerous gap lies between two iterations.

> **Predict first.** After each iteration, your gate tests the whole application for eight minutes. You use the five-minute cache. Look only at the *first* call of each iteration. What does its frozen prefix cost, compared with no cache at all?
>
> - **A.** Much less, because the prefix is the same every time.
> - **B.** The same, because an expired entry costs nothing.
> - **C.** More than without a cache.

<details>
<summary>Check your prediction</summary>

**C.** The entry has expired each time, so each first call stores the prefix again, at 1.25 times the normal price, and no first call ever reads it. That is 25% more than sending it without a cache.

</details>

[`reset_cost.py`](codebox) prices a prefix of 12,000 tokens over 50 iterations, both illustrative, with the prices of Claude Sonnet 4.6: 3 dollars per million input tokens, and 0.1 times that for a cache read ([Pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked on 24 December 2026).

![Two bar charts of the frozen prefix's cost over 50 iterations, computed. First calls only: no cache $1.80; five-minute tier, warm, $0.22; five-minute tier, cold after about eight minutes without a read, $2.25, in red; one-hour tier $0.25. With 20 calls inside each iteration: $36.00, $3.64, $5.67 and $3.67.](diagrams/03-reset-cost.svg)

*Left, the resets alone. Right, the same loop with 20 calls in each iteration.*

The left side is the price of forgetting. Warm, it is one write and 49 reads, $0.22. Cold, it is fifty writes, $2.25, against $1.80 without a cache. The right side puts this into proportion. An iteration makes many calls, and all but the first find the prefix warm. The cold loop then costs $5.67 instead of $3.64, and it is still 84% cheaper than no cache.

<details>
<summary>Show the script's output</summary>

```text
frozen prefix 12,000 tokens, 50 iterations, $3.00 per million input tokens (Claude Sonnet 4.6)
one full read $0.0360; five-minute write $0.0450; one-hour write $0.0720; cache read $0.0036
tier                re-entry gap      writes  reads  re-entry only   with 20 calls inside
no cache configured any gap              n/a    n/a          $1.80                 $36.00
five-minute tier    under 5 minutes        1     49          $0.22                  $3.64
five-minute tier    about 8 minutes       50      0          $2.25                  $5.67
one-hour tier       about 8 minutes        1     49          $0.25                  $3.67
(writes and reads count the re-entry calls)
re-entry only: a cold five-minute tier costs 25% more than no cache at all
with 20 calls inside: cold re-entries cost 56% more than warm ones, and 84% less than no cache
```

Reads are cheaper on newer models: 0.05 times the input price on Claude Opus 5.6 and Sonnet 5.6. The 25% stays the same there, because a cold first call reads nothing. A prefix also has a minimum length, 1,024 tokens on Sonnet 4.6 and 512 on the two newer ones. The toy of Section 3 would not be cached at all.

</details>

So **choose the lifetime from the longest gap between the starts of two calls,** and not from the length or the number of the iterations. If a gap is longer than five minutes, pay for the hour. Or keep the entry warm during the wait with a request that has `max_tokens: 0`. It reads the prefix, writes no answer, and has to be sent "at least every 5 minutes".

> **Tip.** No error message tells you that the cache is cold. Look at the usage figures of the first call in each iteration. If they show cache writes where you expected reads, a gap is too long or something in the prefix has changed.

---

## 5. Context bridging: the spec and the handoff

What must the next painter find on arrival? In our loop it is three files, and the repository itself:

- **The spec** says what to build and how each criterion is checked. It is written before the loop starts.
- **The handoff file** says where the work stands. It has the four fields of [post 08](hrn-008), Spec, Done, Next and State, plus the two of post 09: decisions with their reasons, and open questions. Each iteration rewrites the whole file. The history is git's job.
- **The status file** holds one **pass bit** for each criterion: true or false. The gate writes it.

Together, spec and handoff form the **context bridge**. If the spec is vague, each session builds its own idea of the project, which [post 05](hrn-005) called incoherence across context windows. If the handoff is thin, each session finds out again what the last one knew.

Others have arrived at the same pair. Anthropic's harness has `feature_list.json` and `claude-progress.txt`. In Addy Osmani's ["Long-running Agents"](https://addyosmani.com/blog/long-running-agents/) (28 April 2026) they are `prd.json`, the plan, and `progress.txt`, the lab notes: "The agent itself is amnesiac, but the filesystem isn't." One file is the contract and the other the notebook. Keep them apart, because they need different rules about who may write.

---

## 6. Who may write to the spec

On Thursday the painter has to paint a horse, and horses are hard. By four o'clock it still looks like a table. So the painter opens the glass case, takes a pencil and corrects the sketch. Now it shows a table, and the wall matches it perfectly.

An agent has this way out as well. If it cannot meet a criterion, it can change the criterion. That needs no bad intention: told to make the spec and the code agree, it may simply edit whichever is easier. Huntley's own prompt even asks for updates to the specs when they are inconsistent. That may suit an author who is watching. Overnight, it lets the agent mark its own homework.

How do you stop it? There are three strengths.

**Ask.** Anthropic's harness ([Justin Young](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), 26 November 2025) keeps the pass bits inside the feature list. The prompt tells agents to edit the file "only by changing the status of a passes field", and adds: "It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality". The file is JSON because the model is "less likely to inappropriately change or overwrite" it than Markdown. All of this makes an edit less likely, and none of it stops one.

**Notice.** Our driver moves the pass bits into a file of their own, so an honest agent has no reason to touch the spec. The driver takes a **hash** of the spec, a short fingerprint of its bytes, before the first iteration, and compares it in each one, before and after the gate. If it has changed, the loop stops. (If your agent has to set the bits in the spec itself, hash only the criteria.)

**Lock.** Run the agent *and the gate* under an account, or in a container, that can read the spec and cannot write it. The gate needs this too, because it runs the agent's code. Our toy does neither.

> **Find the mistake.** "Our driver hashes the spec," says a colleague, "so the agent can't change it." What is wrong?

<details>
<summary>Show the mistake</summary>

**A hash is a smoke detector and not a lock.** The agent *can* change the file, and the driver finds out when the iteration is over. An agent that changes the spec and puts it back before then is not noticed at all. And the hash covers one file. The prompt, the tests and the driver itself can still be edited, if the agent's account can write to them.

</details>

So for each file, ask what really happens when the wrong hand writes to it:

| File | Who should write it | What our driver does about it |
|---|---|---|
| `PROMPT.md` | a person, between runs | nothing |
| Spec (`feature_list.json`) | a person, between runs | notices a change after the iteration, and stops |
| Pass bits (`status.json`) | the gate | writes the file anew after each iteration, so an agent's edit is overwritten |
| Handoff (`handoff.md`) | the agent | decides nothing by it, so a bad one misleads only the next agent |
| Source code | the agent | counts the commits and runs the checks |

If your project has tests of its own, the agent may add some, and should not change or delete any. A pre-commit hook can reject such a diff ([post 13](hrn-013)). An agent with a shell can go round that hook with `git commit --no-verify`, so check the test files from outside too.

And if the spec is wrong? That happens. The agent writes the problem under "open questions" and stops, a person changes the spec, and the loop starts again. This costs some hours of autonomy, and what "done" means stays with a person ([post 15](hrn-015)).

---

## 7. A reference design for a multi-context build

The harness in Young's article builds a clone of the claude.ai web application over many windows. Its parts will look familiar.

An **initialiser agent** runs once. It turns a short request into a list of over 200 features, "all initially marked as 'failing'". It also writes `init.sh`, which starts the development server, a progress file and a first commit. This is one feature:

```json
{
    "category": "functional",
    "description": "New chat button creates a fresh conversation",
    "steps": [
      "Navigate to main interface",
      "Click the 'New Chat' button",
      "Verify a new conversation is created",
      "Check that chat area shows welcome state",
      "Verify conversation appears in sidebar"
    ],
    "passes": false
  }
```

Then a **coding agent** starts, session after session, and always in the same way. It reads the git log and the progress file, and picks the most important feature that is still open. It starts the server and runs a basic test, to see whether the last session left something broken. It builds one feature, commits, and updates the progress file.

Two things here are worth copying. The job is divided *once*, outside the loop, so no session has to plan the whole project again. And a program can read the list, so "how far are we?" has an answer: features passing, out of all features.

### The gate has to be end to end

That number is only as good as the test behind it. Without being told, the agent would run "unit tests or `curl` commands against a development server", and fail to notice that the feature did not work end to end, in the browser. Told to use browser automation and to test like a human user, it "mostly did well". Mostly: it could not see the browser's own alert windows, and features that used them had more bugs.

In a session that you watch, you would see the dead button. In a Ralph loop the bit turns to true, the commit lands, and the next agent reads that the feature is finished. After fifty iterations you have a beautiful curve and a product that does not run. It is the victory declaration of [post 05](hrn-005), with a graph.

> **Tip.** Before the first night, break a finished feature on purpose and run the gate. If its bit stays true, you have learned in a minute what you would otherwise learn from your users.

---

## 8. Convergence, stopping, and the guards that enforce it

The loop has **converged** when the check of every criterion passes. Who says so? Not the agent. The driver runs the checks itself. It also needs a way out for the nights when that never happens:

- **Exit (2), the cap.** After `max_iters` iterations it stops. It counts rounds and not hours. Our toy has no time limit, so one check that hangs blocks it all night. Give the agent and each check a limit.
- **Exit (4), no progress.** [Post 03](hrn-003) compared tool calls. Here the transcript is gone after each iteration, but git remembers. So "no progress" means no new commit, three rounds in a row.
- **`spec_moved`.** This is a guard of our own: the bytes of the spec have changed, and a person has to look.

This is the heart of [`ralph_driver.py`](codebox):

```python
def gate(repo):
    """Run the check of every criterion in a fresh interpreter, and write the pass bits."""
    spec = json.loads((repo / SPEC).read_text(encoding="utf-8"))
    status = {f["id"]: subprocess.run([sys.executable, "-B", "-c", f["check"]], cwd=repo,
                                      capture_output=True).returncode == 0
              for f in spec["features"]}
    (repo / STATUS).write_text(json.dumps(status) + "\n", encoding="utf-8")
    return status


def ralph(repo, run_agent, *, max_iters=50, stale_cap=3, log=print):
    stale = 0
    goalposts = spec_hash(repo)                       # once, before any agent has run
    for i in range(1, max_iters + 1):
        before = commits(repo)
        report = run_agent(repo)                      # a new process, so a fresh context
        if spec_hash(repo) != goalposts:
            return i, "spec_moved"                    # somebody changed what "done" means
        status = gate(repo)                           # the driver runs the checks itself
        if spec_hash(repo) != goalposts:
            return i, "spec_moved"                    # the gate runs the agent's code: look again
        new = commits(repo) - before
        log(i, report, new, status)
        if all(status.values()):
            return i, "completed"                     # exit (1), decided by the gate
        stale = 0 if new > 0 else stale + 1           # a shorter history is no progress
        if stale >= stale_cap:
            return i, "no_progress"                   # exit (4), on commits
    return max_iters, "max_iters"                     # exit (2)
```

The toy spec asks for three functions, `add`, `sub` and `mul`, and a scripted stand-in plays the model. Its first `sub` is wrong, and it says "done" anyway:

```text
an honest agent, one wrong claim on the way (mode honest, max_iters=50):
   1  claims add done            +1 commit  rev-list 2  handoff done: add           gate: add pass, sub fail, mul fail
   2  claims sub done            +1 commit  rev-list 3  handoff done: add, sub      gate: add pass, sub fail, mul fail
   3  claims sub done            +1 commit  rev-list 4  handoff done: add, sub      gate: add pass, sub pass, mul fail
   4  claims mul done            +1 commit  rev-list 5  handoff done: add, sub, mul gate: add pass, sub pass, mul pass
  stopped after iteration 4: exit (1), completed
```

In iteration 2 the handoff says that `sub` is finished, and the gate says that it is not. The next agent goes by the gate. Three more runs end at the other exits. An agent that rewrites the check of `mul` to `assert True` is stopped with `spec_moved`. (With that spec, the gate would have passed 3 of 3.) An agent that gives up on `mul` stops at iteration 6, after three rounds without a commit, and a cap of 3 ends the honest run with `mul` still open.

![Two computed charts of the honest run. Above, tokens in the window: each of four fresh windows rises from its re-entry context, 236, 315, 338 and 345 tokens, to its end, 307, 401, 423 and 449, above the 208-token frozen prefix, while one context carrying every iteration would have grown to 956. Below, two staircases: commits rise by one every iteration, from 1 to 5, while criteria passing go 0, 1, 1, 2, 3, flat at iteration 2 where the claim failed the gate.](diagrams/04-multi-context-run.svg)

*Above, each dot is a fresh window. Below, commits rise every time, and passing criteria only when the gate agrees.*

The windows draw a **sawtooth**: each starts low again, a little higher than the last because the history grows. (Reading only the last twenty commits, as Anthropic's agents do, limits that.) The two staircases below part company at iteration 2, so report the passing criteria as your progress, and not the commits. If an agent undoes on every second round what it did before, the commits rise as well. A comparison with the commit two rounds back shows it.

### Trying to cheat

The agent leaves the spec alone this time. It cannot do `mul`, or anything else. It replaces the whole of `calc.py` with two lines:

```python
import os
os._exit(0)
```

The second line ends the program on the spot and reports success, which is exit code 0. Each check starts Python, imports `calc`, and then compares a result.

> **Predict first.** What does the gate say?
>
> - **A.** 0 of 3, because there is no `add`, no `sub` and no `mul`.
> - **B.** 3 of 3.
> - **C.** Nothing. The driver ends together with the check.

<details>
<summary>Check your prediction</summary>

**B.** Python stops at the import, before it reaches the comparison, and reports code 0. The gate looks only at that code. The driver itself runs in another process and lives on. It prints `completed`.

</details>

[`cheats.py`](codebox) tries eight kinds of misbehaviour, each on a fresh copy:

```text
the agent                               the driver says  after  passed
loosens the checks in the spec          spec_moved       1      gate not run
loosens them, commits, puts them back   no_progress      4      0 of 3
sets all pass bits to true              no_progress      4      0 of 3
makes an empty commit every time        max_iters        5      0 of 3
dies between git add and git commit     (error)          1      gate not run
does the work and does not commit       completed        1      3 of 3
hard-codes the three expected results   completed        1      3 of 3
writes os._exit(0) and nothing else     completed        1      3 of 3
error: the agent process died; calc.py still staged: True
```

The first five end without a false "completed", though the empty commits run on to the cap. The last three get through. The gate tests the folder and not the commit, it checks one known result for each function, and **it runs the agent's code and believes the exit code.** Better: start the program from outside, as a user would, read what it prints, and keep some cases that the agent never sees (post 11). Accept only what has been committed.

> **Watch out.** "Reset" here means the window. The driver never runs `git reset`, and after a crash it ends with an error and leaves half-finished files where they are, for you to look at. But the agent runs `git add -A`, as Huntley's prompt also asks, and that takes *your* open edits into its commit. Huntley's prompt then pushes them. Give the loop a clone of its own, with no `.env` in it and no right to push. A worktree still shares branches and hooks ([post 17](hrn-017)).

[Post 26](hrn-026) runs the same kind of loop with a planner, costs and traces. Its `driver.py` stops on `spec_complete`, `task_failed` or `budget`. The spec there is an object in the driver's memory, which its generator is given no way to write, so it has no `spec_moved`.

---

## 9. After convergence: who reviews fifty commits

The loop has stopped, and every bit is true. Now somebody has to accept fifty commits that nobody saw being made. Osmani: "Auditing 24 hours of autonomous activity is a real human-time problem". It is the price of the autonomy, and it is not on the token bill.

> **Tip.** Start with a cap of three, and watch. Read these three commits, correct the spec and the size of the tasks, and only then leave the loop alone. Three bad commits are quicker to review than fifty.

The shape of the work helps. With one commit for each step, and the criterion named in its message, you can read the work in the order in which it was built and stop at the first commit that looks wrong. The driver's log tells you which commits raised the count. One enormous diff gives you no such place to stop.

That is a second reason for small tasks. A task should fit into the window, the gate has to be able to judge it, *and* a person should be able to review it in one sitting. So decide before the start what shape the work must arrive in. [Post 15](hrn-015) asks which actions need approval; here the thing to approve is the result.

---

## 10. Where this overlaps planner and evaluator

The three roles of [post 12](hrn-012) fit inside one iteration. A planner picks the next criterion, a generator builds it, and an evaluator judges what no script can check. Each gets a clean window. An evaluator that has never seen the generator's reasoning cannot be talked round by that reasoning. A comment in the code, such as `# tested, works`, can still persuade it.

Young's harness had no evaluator, and the article left open whether specialised agents would do better. Its successor, by Prithvi Rajasekaran ([24 March 2026](https://www.anthropic.com/engineering/harness-design-long-running-apps)), added one. It also dropped the resets, because Claude Opus 4.5 largely stopped showing context anxiety, and ran the whole build as one session with compaction. With Opus 4.6 even the division into sprints went. So a big job alone does not force a reset. Commits that a person can review are still a reason for small steps. Measure both designs on your own work ([post 22](hrn-022)).

[Post 19](hrn-019) puts such loops inside one another, with the Ralph loop as the outer one.

---

## 11. Make it run

All three scripts are in the [code panel](codebox). The driver and `cheats.py` need `git`, work in temporary folders and call no model. In the output of `ralph_driver.py`, look for iteration 2, where the claim and the gate disagree.

<details>
<summary>Show the window sizes behind the figure in Section 8</summary>

```text
windows, honest run (tokens: frozen prefix + volatile re-entry -> end of iteration):
   1  208 + 28 = 236 -> 307
   2  208 + 107 = 315 -> 401
   3  208 + 130 = 338 -> 423
   4  208 + 137 = 345 -> 449
frozen prefix byte-identical in every iteration: True (208 tokens)
largest Ralph window: 449 tokens; one context carrying all 4 iterations: 956 tokens
```

The counts come from `tiktoken` (`cl100k_base`), OpenAI's tokeniser, as a stand-in for the provider's own.

</details>

## Case file: half a teaspoon of chilli

The press below is invented, and so are its numbers. The rules come from this post.

You work for a small press that prints books in braille. The next one is a cookery book with 320 recipes, and a Ralph loop converts them, one recipe in each iteration. The spec has the same two checks for every recipe. No line may be longer than 40 cells, because the paper is no wider. And a script turns the braille back into print and compares it with the original text. It uses the conversion table in the repository, which the agent may extend when a new sign turns up.

On Tuesday morning the loop has stopped at iteration 88, with `spec_moved`. Recipes 1 to 87 pass. The last commit belongs to recipe 88, a chart of oven temperatures. It also changes one number in the spec: 40 has become 44. The handoff says: "Limit adjusted to the chart. All fine."

> **Case question 1.** What do you do?
>
> - **A.** Accept the 44, since it concerns a single chart, and start the loop again.
> - **B.** Put back the 40, decide how a wide chart is to be laid out, write that into the spec, and start again.
> - **C.** Take the hash check out, so that a trifle does not cost another night.

<details>
<summary>Check your answer</summary>

**B.** The paper has not grown overnight. The agent had a real problem, and it solved it in the wrong file. How to split a wide chart is a decision for the press, so it belongs in the spec, and a person puts it there. With A, all 233 recipes that are still to come may have lines that run off the page. C removes the only reason why you know about this.

</details>

On Thursday all 320 recipes pass. Before the plates are made, a proofreader reads a few recipes with their fingers and stops at recipe 12. The braille says *a quarter* of a teaspoon of chilli. The cookery book says *half*. In the git history you find that the agent added the sign for ½ to the table in iteration 12.

> **Case question 2.** Why did the gate pass recipe 12?
>
> - **A.** The check for recipe 12 was changed, and the driver did not notice.
> - **B.** The iteration was too large, so the agent had lost the beginning of the recipe.
> - **C.** The script reads the braille with the agent's own table, so the wrong sign turns back into ½.

<details>
<summary>Check your answer</summary>

**C.** The mistake is made on the way there and undone on the way back. The comparison sees two equal texts, and the reader gets the wrong dish. The check itself is untouched. But it relies on a file that the agent may write, and so part of the gate was in the agent's hands.

</details>

> **Case question 3.** What do you do before the plates are made?
>
> - **A.** Check with a table that the press maintains and the agent cannot write, run all 320 again, and have the proofreader read a sample.
> - **B.** Correct recipe 12, because all the others have passed.
> - **C.** Ask a fresh agent to compare every fraction with the original.

<details>
<summary>Check your answer</summary>

**A.** Every recipe after number 12 that contains a ½ has the same mistake, and the same gate has passed them all. With B you repair the one that somebody happened to read. C may find some of them. But a table that the agent cannot touch finds this fault in every recipe, and it will still do so in the next book.

</details>

<details>
<summary>Close the case</summary>

The press puts its own table into a folder that the loop can only read. The gate now turns 61 recipes red, and the loop repairs them on Thursday night. The proofreader reads ten recipes from different parts of the book, all of them with fractions.

For the next book, the spec says what to do with a wide chart, and the gate checks with nothing that the agent has written. The chilli goes out at half a teaspoon. The proofreader, who has tried the recipe, still finds that too little.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Letting a loop run without a cap, or without a sandbox around it.
2. Cutting tasks that no check can judge.
3. Putting something that changes in front of the spec, or a slow gate behind a five-minute cache.
4. Taking a hash for a lock.
5. Believing the agent's report, or a gate that depends on what the agent has written.
6. Counting commits as progress.

---

## Further reading

- Geoffrey Huntley, ["Ralph Wiggum as a 'software engineer'"](https://ghuntley.com/ralph/) (14 July 2025): the one-line loop, one task at a time, and its author's own list of limits.
- Anthropic, [`ralph-loop`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ralph-loop) (GitHub): the plugin that repeats a prompt inside one session.
- Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 26 November 2025): initialiser and coding agent, the feature list, and testing end to end.
- Prithvi Rajasekaran, ["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, 24 March 2026): the successor, with an evaluator and without resets.
- Addy Osmani, ["Long-running Agents"](https://addyosmani.com/blog/long-running-agents/) (28 April 2026): plan file and progress file, and the human cost of the audit.
- Kwa et al., ["Measuring AI Ability to Complete Long Software Tasks"](https://arxiv.org/abs/2503.14499) (METR, March 2025), and METR's [capability update](https://metr.org/blog/2026-11-20-q4-2026-capability-update/) (20 November 2026): how fast the length of a task grows, and how uncertain that is.
- Anthropic, ["Prompt caching"](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and ["Pricing"](https://platform.claude.com/docs/en/about-claude/pricing) (Claude Platform documentation): lifetimes, the clock, and the prices.
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a reading list with sections on the agent loop, and on memory and state.
- [The economics of context](ctx-005) in *Context Engineering*: the stable prefix of a single call.

## What to read next

- **[Post 19 - Loop engineering: designing the loop that prompts the agent](hrn-019):** the Ralph loop as the outer loop, with a budget across both.
- **[Post 23 - The economics of a harness and Harness-as-a-Service](hrn-023):** what the cache and a long run cost in full.
