# 16 - Multi-agent orchestration: topologies, and when not to

> **TL;DR.** If one agent is good, a team of them should be better, and sometimes it is. In this post we compare four ways to arrange several agents, and we ask of each who decides what happens next. Then we work out what a team costs in tokens and in time, and what to do when one of its members does not come back. The best evidence points in both directions, and what decides is the shape of the work.

![Four panels, each naming who writes the control flow: a single agent running its own sub-tasks, the model; a lead dispatching four workers and merging, the engineer and the lead; a pipeline of draft, edit and fact-check, the engineer; four peers around a shared repository, nobody centrally.](diagrams/01-topologies-gallery.svg)

*Four shapes. The control flow is the answer to "who decides what runs next?"*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Start with one agent.** A team has to earn its place on every run.
- **The shape of the work decides.** In one controlled study with matched reasoning budgets, a lead with workers scored 81% higher than one agent on financial analysis, and 50% lower on step-by-step planning.
- **Much of a team's advantage is spending.** Compare it with one agent that may use the same number of tokens.
- **Reading splits well, and writing does not.** The worst conflict is the one that merges without a complaint.
- **Four workers are not four times as fast.** You wait for the slowest one, and for the lead. In our example that gives 1.2 times.
- **Choose what happens after a failure before you start.** Fail the run, retry and mark the gap, or ask a person.
- **A policy sees only the failures that somebody reports.** An empty answer counts as a result until code checks it.

**Have ten minutes?** Read [Section 4](#4-read-fan-out-is-cheap-write-fan-out-is-not) for the conflict that nobody sees, [Section 5](#5-when-multi-agent-genuinely-pays) for the evidence, and [Section 8](#8-choose-the-partial-failure-policy-before-the-fan-out) for failures.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 08 - State and the filesystem: durable memory and git as state](hrn-008), state on disk and the filesystem as the bus between steps.
>
> **Safe to skip?** You can skip this post if you can already say who writes the control flow in each multi-agent topology, price a fan-out against one agent in tokens and seconds, and choose what a lead does with a failed worker before dispatching any.
>
> **After reading, you will be able to:**
>
> - Separate a harness from an orchestrator, and name the four topologies and who writes the control flow in each.
> - Steelman the single-agent default, and tell a cheap read fan-out from a write fan-out whose agents must agree.
> - Price the coordination tax of a fan-out in tokens, cached and uncached, and in wall-clock set by the slowest worker.
> - Coordinate agents through shared files, and choose a partial-failure policy before the fan-out rather than after a failure.
> - Apply the decision framework: default to one agent, justify every extra one, and treat isolation as the exception.

---

## 1. Harness versus orchestrator

Eight friends cook one risotto. One chops the onions, one grates the cheese, one lays the table, and for ten minutes it goes splendidly. Then they reach the pan. Three of them salt it, each a sensible amount. One turns the heat up, and another turns it down. The rice takes its eighteen minutes, however many people watch. The eighth friend went out for wine, and nobody notices that they have not come back until somebody lifts an empty glass.

At nine o'clock there is a great deal of risotto, and nobody can eat it. Nobody did anything wrong, either.

Swap the friends for agents, and you have the subject of this post. A **harness** drives *one* agent through its loop, with its tools, its state and its checks. An **orchestrator** coordinates *several* agents as units, one level up. It is component 09 on the map of [post 02](hrn-002).

The dividing line is who owns a task, and not how many models are called. The planner, generator and evaluator of [post 12](hrn-012) have three separate contexts, and they serve one task with one definition of done, so that is still a harness. Once agents have tasks of their own, somebody has to divide the work, bring the results together and deal with the gaps. That is **orchestration**.

The line also tells you where to repair. "The agent does not check its work" is a harness problem ([post 11](hrn-011)). "Three agents overwrite each other's edits" is an orchestration problem. Mix them up, and you polish prompts when you needed a list of who does what, or you hire a team when one agent only lacked a test.

> **Good to know.** [Isolate strategies](ctx-013) in *Context Engineering* looks at the same agents from the inside: a sub-agent as a clean window, and the contract that decides whether a piece of work can be handed over at all. We take that contract as given and look at the team.

---

## 2. Four topologies, and who writes the control flow

A **topology** is the arrangement of the agents: who starts whom, and where the results go. We use four, as in the figure at the top:

- **Single agent.** One agent splits its task into sub-tasks and runs them itself. If it starts a helper and one loop still owns the task, it is still this shape. This is the default.
- **Orchestrator-worker.** A **lead** divides the task, sends the pieces to **workers** at the same time, and combines what they return. Sending out is called the **fan-out**.
- **Pipeline.** Each agent hands its result to the next: draft, then edit, then fact-check.
- **Swarm.** Many equal agents work on shared files without a lead. [Post 17](hrn-017) is about this shape.

They differ most in who writes the **control flow**, the decision about what runs next. It can be code that you wrote in advance, or a model that chooses during the run. A fixed path is easier to limit, to trace and to repeat. A model that chooses can handle a task that you could not divide beforehand.

| Shape | Who writes the control flow | What you have when it goes wrong |
|---|---|---|
| Single agent | The model, inside one owning loop | One trace, one context |
| Pipeline | The engineer, fixed at design time | One trace per stage, so a fault can be placed |
| Orchestrator-worker, fixed split | The engineer, split included | A trace per worker, and a merge where they meet |
| Orchestrator-worker, lead splits | The engineer writes dispatch and merge; the lead model chooses the split | The same, and the split can change from run to run |
| Swarm | Nobody centrally; the repository | Interleaved traces without a common order |

Look at the fourth row. The code around it is as fixed as in the third, and still two runs of one task can be divided differently. A failure on Tuesday may not come back on Wednesday, because on Wednesday there was no such piece. So keep a trace for every agent ([post 21](hrn-021)).

One step further, the lead looks at the results and decides whether to send out more workers. Now a model writes the control flow as well. Anthropic's ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (Schluntz and Zhang, 19 December 2024) draws its line between a **workflow** and an **agent** there: predefined code paths on one side, and on the other a model that directs its own process. Our pipeline is its "prompt chaining", the fixed split is "sectioning", and the fourth row is "orchestrator-workers". All three are workflows. *Context Engineering* calls the lead that keeps deciding a **supervisor**.

> **Tip.** Before you choose a shape, ask one question: does anybody have to decide the next step *during* the run? If not, write it in code. It will do the same thing tomorrow.

---

## 3. The steelman for staying single

A steelman is the strongest form of an argument that you may not share. This one starts from Walden Yan of Cognition, whose essay ["Don't Build Multi-Agents"](https://cognition.com/blog/dont-build-multi-agents) (12 June 2025) advised most people not to. In our summary, one agent has three things that a team gives up:

- **The whole context.** Each worker sees its slice, and every handoff loses something.
- **One place to look.** A team adds failures of its own: stale views, lost messages, and a merge that believed a wrong result.
- **No coordination.** Each boundary between agents costs work that is not the task.

### The salt in the pan

The first point goes deeper than it looks. In the essay's example, which [isolate strategies](ctx-013) tells in full, two sub-agents build parts of one game. Give both the full task, and they can still come back with "completely different visual styles". The principle behind it: "Actions carry implicit decisions, and conflicting decisions carry bad results."

An **implicit decision** is a choice that nobody wrote down, such as an art style, a unit or a naming scheme. Three friends made one each when they reached for the salt. Such a conflict raises no error. Each piece looks reasonable, and only the whole is wrong.

You can write the decisions down before you divide the work, in a shared spec ([post 18](hrn-018)) or a memory file ([post 10](hrn-010)). That helps as far as somebody foresaw what would need deciding. One agent does not have to foresee it. It decides once, and the decision stays in its context.

### What the author says today

Ten months later Cognition was running several agents in production, and Yan narrowed the argument (["Multi-Agents: What's Actually Working"](https://cognition.com/blog/multi-agents-working), 22 April 2026). Such systems "work best today when writes stay single-threaded" and the other agents contribute intelligence rather than actions, for example as a reviewer. A manager may split work among child agents and combine their results. Swarms, "arbitrary networks of agents negotiating with each other", are "mostly a distraction".

So the default moved from *one agent* to *one writer*. This is one company's experience, without a published comparison, and its own product goes further: in Devin, a coordinator hands pieces to [child sessions that work in parallel](https://cognition.com/blog/devin-can-now-manage-devins), each on its own virtual machine, and has to resolve their conflicts.

---

## 4. Read fan-out is cheap; write fan-out is not

Why does the onion chopping go well, and the salting not?

[`fan_out.py`](codebox) runs one job of each kind, with a lead and four scripted workers. In the **read** job, each worker counts the errors in one of four service logs. The lead adds up the counts, and the sum is exactly what a single agent finds.

In the **write** job, each worker adds the settings of one feature to the same file. None of them sees the others. Two settings come back twice with different values: a timeout of `"30s"` against `10`, and two date formats. The lead's merge compares settings by name, so it notices both.

It does not notice the third disagreement. One worker wrote `http.session_ttl_s = 3600`, and another wrote `cache.session_minutes = 30`. The names differ, so the merge is content. In production, one service would end a session after an hour and the other after thirty minutes.

![Computed from the snippet. Left, four read workers whose merge equals the single agent's answer, 0 conflicts. Right, four write workers on one settings file: two keys written twice with different values, and a session lifetime of 3,600 seconds against 30 minutes under different keys, which merges cleanly.](diagrams/02-read-vs-write-fan-out.svg)

*Red lines are conflicts that the merge sees. The dashed one it does not see.*

A reported conflict is the cheap kind, because somebody looks at it. The expensive kind passes with a green tick. So a write fan-out needs an answer to "how do we *prevent* conflicts?", and not only "how do we find them?".

> **Watch out.** "It only reads" is no guarantee. Counting errors in separate logs needs no agreement. Two agents that read about the same thing and each *judge* it can contradict each other, as in the opening of [isolate strategies](ctx-013). Ask whether two results could be about the same question.

How much does this matter with real models? In CooperBench (Khatua et al., [arXiv 2601.13295](https://arxiv.org/abs/2601.13295), January 2026), two agents each add one feature to the same code and can send each other messages. GPT-5 and Claude Sonnet 4.5 succeeded in about 25% of the tasks, roughly half as often as one agent that built both features. Messages reduced the merge conflicts, and success did not measurably improve. The features were chosen because they could get in each other's way, so this tests the pan and not the onions.

The makers of coding agents advise accordingly. OpenAI's [Codex documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents) recommends starting parallel agents on "read-heavy tasks" and being more careful with "write-heavy workflows". Claude Code has [agent teams](https://code.claude.com/docs/en/agent-teams), still experimental and switched off by default. Its page warns that two teammates who edit the same file overwrite each other, and for work with many dependencies it recommends a single session or sub-agents (both checked on 24 December 2026).

---

## 5. When multi-agent genuinely pays

Now the other side, and the number that everybody quotes. In Anthropic's research system, a lead on Claude Opus 4 with sub-agents on Claude Sonnet 4 "outperformed single-agent Claude Opus 4 by 90.2% on our internal research eval" (Hadfield et al., ["How we built our multi-agent research system"](https://www.anthropic.com/engineering/multi-agent-research-system), 13 June 2025).

We grade this as *reported* ([post 04](hrn-004) explains the grades). The evaluation is internal, and the article does not say that both sides had the same token budget. It is open about why teams work: "mainly because they help spend enough tokens to solve the problem". On another test, BrowseComp, where agents hunt for facts that are hard to find, "token usage by itself explains 80% of the variance".

> **Find the mistake.** A colleague puts the two numbers together: "Tokens explain 80%, and the team is 90% better. So 72 points of the gain are tokens, and good teamwork adds the other 18." What is wrong?

<details>
<summary>Show the mistake</summary>

**A share of the variance is not a share of the gain.** The 80% says how closely the *differences between runs* on BrowseComp follow the tokens they used. It does not divide up an improvement, and it comes from a different test than the 90.2%. To learn how much of the gain is spending, you would have to give the single agent the same number of tokens and run it again.

</details>

### The same nominal budget for both sides

Researchers have tried that. Kim et al. at Google and MIT (["Towards a Science of Scaling Agent Systems"](https://arxiv.org/abs/2512.08296), version of April 2026) compared one agent with four kinds of team on six benchmarks. Tools, prompts and, the authors say, the total of reasoning tokens were the same for both sides, so we grade it *controlled*. The match is not perfect: the lead's team took almost four times as many turns, and it solved about a third as many tasks per token. Part of any gain may still be spending.

On financial analysis, a lead with three workers scored 0.63 and a single agent 0.35. The study also had planning tasks in a game world, where each step builds on the one before.

> **Predict first.** On the planning tasks, one agent scored 0.57. What did the lead with three workers score, on the same nominal budget?
>
> - **A.** About 0.75, because three workers can check each other's plans.
> - **B.** About 0.28, because the steps cannot be divided.
> - **C.** About 0.57, because the budget is the same.

<details>
<summary>Check your prediction</summary>

**B.** It scored 0.28, about half. There was nothing to do side by side. The team invented work, such as an agent for looking up a recipe that one call would have returned, and it spent tokens on messages that the single agent spent on thinking.

</details>

| Benchmark | Lead with workers, against one agent |
|---|---|
| Financial analysis | 81% higher |
| Web research (BrowseComp-Plus) | about the same |
| Office tasks | 1% lower |
| Repairing software (SWE-bench Verified) | 3% lower |
| Command-line tasks | 19% lower |
| Planning in a game | 50% lower |

These are relative changes, and the two software rows rest on 20 tasks each, so read 3% as no difference. Teams of equals that discuss their answers did better on web research (9% higher than one agent) and on office tasks (6%). Averaged over all teams and benchmarks, the difference was close to zero, with an enormous spread. Teams also helped less where one agent already did well, from a score of about 0.45 on.

Two limits speak for the teams. The authors did not tune the prompts for each arrangement, and the budgets were small, 4,800 reasoning tokens per task on average. A long research run may behave differently.

A second study looked at questions that need several facts in a row, without tools (Tran and Kiela, [arXiv 2604.02460](https://arxiv.org/abs/2604.02460), 2026, a preprint). With equal thinking budgets, one agent was the best or level with the best, except at a tiny 100 tokens. In a test with one model, the authors replaced 70% of the agent's own notes with random tokens, and a team that worked step by step won. When they added irrelevant sentences instead, one agent stayed ahead. Splitting helped against corruption, and not against clutter.

### So when does a team earn its place?

Anthropic's own later advice is sober: its teams typically use 3 to 10 times more tokens than one agent for equivalent work, and often take longer overall. The benefit is "thoroughness, not speed" (["Building multi-agent systems"](https://claude.com/blog/building-multi-agent-systems-when-and-how-to-use-them), checked on 24 December 2026). Here is how that looks for familiar jobs:

| Task | Shape | Why |
|---|---|---|
| Summarise 100 documents | Fan-out | Each summary stands on its own |
| Draft, edit and fact-check one report | Pipeline | The stages are distinct and have an order |
| Refactor one module, or design a feature with a user | Single agent | Each decision depends on the others |
| Fix 50 unrelated bugs in one repository | Swarm | Only with the machinery of [post 17](hrn-017), because all of them write |
| Review one change for security, speed and style | It depends | Three long readings split well; one reader sees how the three interact |
| Run untrusted code | Isolation | A second agent bought for its walls |

The last row is different from the rest. **Isolation** has nothing to do with speed. You give a risky job to a separate agent with its own sandbox and its own permissions, so that a bad outcome stays there ([post 14](hrn-014)). It is worth its price even if nothing gets faster.

> **Watch out.** The walls are there only if you build them. In Codex, sub-agents take over the sandbox and approval settings of their parent, and in Claude Code a parent in a permissive mode passes that on ([post 15](hrn-015)). A second agent with the same rights is a second agent, and no boundary.

---

## 6. What the coordination tax actually costs

Everything that a team spends on being a team is its **coordination tax**. Let's put it on a bill. [`fan_out.py`](codebox) prices both jobs of Section 4 at the rates of Claude Sonnet 4.6, 3 dollars per million input tokens and 15 per million output tokens ([pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked on 24 December 2026). The prompts are small, the times are chosen, and the tokens are counted with OpenAI's o200k_base, because Claude's tokeniser is not public. Trust the pattern and not the cents.

### Tokens: the prefix is paid per call

Every call starts with the same system prompt and tool descriptions. This **shared prefix** has 1,198 tokens here. One agent reads the four logs in one call and pays it once. The lead and its workers make six calls, one to plan, four to work and one to merge, and pay it six times. The read job then costs 1.7 times as much.

**Prompt caching** gets much of that back. The lead's first call stores the prefix at 1.25 times the input price, and each later call reads it at 0.1 times (0.05 on Sonnet 5.6; [post 09](hrn-009) has the rules). If all calls use the same model and tools, the team now costs 1.2 times as much as one agent. The prefix has to be long enough to be stored, at least 1,024 tokens on Sonnet 4.6.

> **Watch out.** Do not start the lead and all workers in the same instant. "A cache entry becomes available only after the first response starts" ([documentation](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)). Each call that comes too early finds nothing and stores the prefix again, at the higher price. Then caching costs you more than no caching.

That was the easy job. In the write job, each worker also has to read a document of 1,541 tokens with the team's conventions, and the lead reads it again in a seventh call that settles the conflicts. A single agent makes one call and reads the document once.

> **Predict first.** Without caching, what does the write job cost with a lead and four workers, compared with one agent?
>
> - **A.** About twice as much, a little more than the read job
> - **B.** About four times as much, once for each worker
> - **C.** More than six times as much

<details>
<summary>Check your prediction</summary>

**C.** It is 6.5 times, and still 4.5 times with caching. Seven calls pay for the prefix and five of them for the conventions, while the useful output is a few lines. The four workers were supposed to share the work, and what they share is the reading list.

</details>

The rule behind it: **a fan-out saves tokens only if each worker needs clearly less than the whole.** Our jobs read everything once. When each piece is a long loop of tool calls, a single agent reads its old results again on every call, and a worker reads only its own. Then a split can be cheaper, although with caching the advantage can vanish ([isolate strategies](ctx-013) does the sums).

### Time: the slowest worker sets the clock

The four logs take 10, 10, 10 and 90 seconds, because one is much longer. One agent needs 120 seconds. The lead plans for 5 seconds, waits 90 for the slowest worker, and merges for 5. That makes 100 seconds. Four workers have bought a speed-up of 1.2, and the write job, with 15 more seconds for the conflicts, takes 115.

![Computed and illustrative, for the read fan-out. Left, input billed as input-rate tokens: single agent 11,659; lead and four workers 18,065 uncached, 7,188 of it the prefix six times, and 12,974 cached. Right, seconds: 120 for one agent doing 10, 10, 10 and 90 in turn; 100 for 5 of planning, the 90-second worker and 5 of merging.](diagrams/03-the-coordination-tax.svg)

*The read job's bill. "Input-rate tokens" converts cached tokens to the normal price.*

> **Tip.** Divide by the amount of work and not by topic. Four equal pieces of 30 seconds would take 40 seconds in all, three times as fast as one agent. Often the cheapest repair is to cut the long log in two.

<details>
<summary>Show the script's output</summary>

```text
shared prefix (system prompt and 8 tool schemas): 1,198 tokens
log slices: api 1,492, auth 1,490, billing 1,493, search 5,965 tokens
conventions document: 1,541 tokens

read fan-out: count the error codes in four service logs
design                       calls   input  billed as  output   dollars  seconds
single agent                     1  11,659     11,659      60    0.0359      120
lead + 4 workers, uncached       6  18,065     18,065     351    0.0595      100
lead + 4 workers, cached         6  18,065     12,974     351    0.0442      100
merged result equals the single agent's: True; conflicts to reconcile: 0

write fan-out: four features added to one settings file
design                       calls   input  billed as  output   dollars  seconds
single agent                     1   2,760      2,760      61    0.0092      120
lead + 4 workers, uncached       7  17,045     17,045     561    0.0595      115
lead + 4 workers, cached         7  17,045     10,875     561    0.0410      115
keys written twice with different values: 2 (shared.timeout, shared.date_format)
concepts encoded twice with different meanings, merged cleanly: 1 (session-lifetime)
```

The script really waits, at a hundredth of these times, and checks that the measured time agrees with the model within 15%.

</details>

There is a third item on the bill, and it has no price tag yet: the friend who went out for wine.

---

## 7. Shared files as the inter-agent bus

First, how do the agents talk to each other? Often through nothing more exotic than the **filesystem** ([post 08](hrn-008)). A task is a file, a result is a file, and the shared spec is a file that everybody reads. There is no server to run, and the results survive a crash. When agents pick their own tasks, picking one has to be an operation that only one of them can win. [Post 17](hrn-017) builds that.

A lead with workers needs only a few lines, here from [`partial_failure.py`](codebox):

```python
def orchestrate(lead, worker, task, max_workers=4):
    """Fan out independent subtasks, keep the failures visible, then synthesise."""
    subtasks = lead.plan(task)                       # decompose into independent pieces
    results, failures = [], []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        pending = {pool.submit(worker.run, st): st for st in subtasks}
        for future in as_completed(pending):         # the block ends when the slowest one does
            subtask = pending[future]
            try:
                results.append({"subtask": subtask, "result": future.result()})
            except Exception as exc:                 # a failed worker is data, not a crash
                failures.append({"subtask": subtask, "error": repr(exc)})
    return lead.synthesise(task, results, failures)  # the hole is an argument, not a silence
```

The last line matters most. With `synthesise(task, results)`, a lead could build its answer on half the evidence and never know. Here the failures are handed over by name. Nothing forces the lead to use them, but it can no longer say that nobody told it.

This version keeps the results in memory. For a long run, let each worker write its result to a file, and let the lead read the folder.

### What the lead can know

The lead sees reports and not the work. From there, a wrong answer in a confident tone looks just like a right one. Two things help:

- **Workers return what they checked,** and not only what they found. In `fan_out.py` each result has a field `checked`, such as "240 lines of logs/search.log". That is still the worker's word. Better still, code counts.
- **The lead checks the combined result** ([post 11](hrn-011)). A lead that only pastes reports together adds one more place where nobody looked.

---

## 8. Choose the partial-failure policy before the fan-out

Seven friends are back in the kitchen, and one is not. What now? Three answers are worth having, and the work decides which one fits:

- **Fail the run.** This fits when the pieces are needed together. A database change that reached nine of ten servers is broken, and failing the run does not undo the nine. Plan the way back too.
- **Retry, then mark the gap.** This fits a read job, where a missing piece makes the answer thinner and not wrong. Many failures pass by themselves, such as a rate limit. Then say in the answer what is missing, and check that the sentence is still there at the end. Set a minimum too, below which the run fails: with all four workers down, our script returns an empty answer and a note.
- **Ask a person.** This fits when the missing piece is valuable or cannot be undone ([post 15](hrn-015)).

`partial_failure.py` tries them on four documents. The worker on doc-2 fails once, and the one on doc-4 fails every time:

| Policy | Results used | What the lead adds |
|---|---|---|
| none | 2 of 4 | nothing |
| `fail` | none | an error: 2 of 4 subtasks failed |
| `retry_then_degrade` | 3 of 4 | `MISSING: doc-4` |
| `escalate` | 2 of 4 | `ESCALATED: doc-2, doc-4 failed; paused for a human` |

The first row is what you get if you never chose. Half the evidence is gone, and the answer reads like a complete one. So **choose the policy in the same meeting as the topology**. At the moment of failure, the code will do what it already can, and that is to carry on.

<details>
<summary>Show the function and the script's output</summary>

```python
def apply_policy(policy, results, failures, retry, gap_note, escalate):
    """Decide what the lead does with a partial result set. Chosen at design time."""
    if not failures:
        return results, None
    if policy == "fail":
        raise RuntimeError(f"{len(failures)} of {len(results) + len(failures)} subtasks failed")
    if policy == "retry_then_degrade":
        recovered, still_failed = retry(failures)
        return results + recovered, gap_note(still_failed)
    if policy == "escalate":
        return results, escalate(failures)
    raise ValueError(f"unknown partial-failure policy {policy!r}")
```

```text
4 subtasks; doc-2 fails once (rate limit), doc-4 fails every time (unreadable)
no policy           2 of 4 kept; note: None
                    answer: doc-1: uptime 99.95%; doc-3: no incidents
                    nothing in the answer says that 2 of the 4 documents are missing
fail                raised RuntimeError: 2 of 4 subtasks failed
retry_then_degrade  3 of 4 kept; note: MISSING: doc-4
                    answer: doc-1: uptime 99.95%; doc-2: two incidents; doc-3: no incidents
                    worker attempts: doc-1 1, doc-2 2, doc-3 1, doc-4 2
escalate            2 of 4 kept; note: ESCALATED: doc-2, doc-4 failed; paused for a human
                    answer: doc-1: uptime 99.95%; doc-3: no incidents
                    worker attempts: doc-1 1, doc-2 1, doc-3 1, doc-4 1
```

The note says "paused", but this small script does not pause. It returns the note, and a real harness has to stop there.

</details>

### Failures that do not look like failures

Both bad workers raised an exception. Real ones are not always so considerate.

> **Predict first.** The policy is `retry_then_degrade`. The worker on doc-3 raises no error and returns an empty text. What does the lead do?
>
> - **A.** It counts 4 of 4 results and adds no note.
> - **B.** It tries doc-3 once more.
> - **C.** It adds `MISSING: doc-3`.

<details>
<summary>Check your prediction</summary>

**A.** `orchestrate` counts as a failure only what raises an exception. An empty text is a perfectly good return value, so the list of failures stays empty, and the policy is never asked.

</details>

[`awkward_workers.py`](codebox) sends five such workers through the same code:

| The worker on doc-3 ... | What the code does |
|---|---|
| crashes every time | Handled: one retry, then `MISSING: doc-3` |
| returns an empty text | **Not noticed:** 4 of 4, no note |
| answers "Sorry, which report do you mean?" | **Not noticed:** 4 of 4, no note |
| hangs | **Waits for as long as the worker does.** No policy is reached |
| writes something, then times out | Retries, and the entry exists **twice** |

Rows two and three need a check before a result counts, the output contract of [isolate strategies](ctx-013). The script adds a crude one, that the text names the right document, and both holes become `MISSING: doc-3`. It cannot tell whether a finding is true.

The fourth row needs a time limit inside the worker, on each model call and each tool, that raises an error. A limit in the lead is not enough: this lead waits for its threads to end, and Python cannot kill a thread.

> **Find the mistake.** "Our workers send each hotel an email to confirm its prices. If a worker fails, we retry it once. In the worst case, that costs us one more call." What has been overlooked?

<details>
<summary>Show the mistake</summary>

**The first attempt may already have sent emails.** A worker that fails after its fortieth message has still sent forty, and the retry starts again at the first hotel. Retry freely only what reads. For anything that writes, keep a record of what is done and look there first, or give each action a key so that the receiver ignores a second copy.

</details>

> **Good to know.** Claude Code reports some of this for you. If an API error stops a sub-agent, Claude is told that it failed, or gets the partial text with a note ([documentation](https://code.claude.com/docs/en/sub-agents), checked on 24 December 2026). That covers errors, and not a sub-agent that finishes happily with the wrong thing.

---

## 9. A decision framework

Now we can put the questions in order.

![Three gates in order: independent and parallel subtasks, acceptable fragmentation, a gain that covers the tax. A no at any gate falls through to one agent; yes at all three leads to orchestration with two conditions, one writer and a failure policy chosen first. Isolation enters from above, past the gates.](diagrams/04-orchestration-decision.svg)

*"Fragmentation" means that each worker sees only its slice.*

Start with one agent. Add others only if all three gates say yes: the subtasks are independent, each worker can do without the rest of the context, and the gain covers the coordination tax. One "no" sends you back to a single agent with sub-tasks.

Two rules come along. Keep one writer, unless you have the machinery of [post 17](hrn-017). And settle the failure policy before the first worker starts. Isolation skips the gates, because there you pay for the walls.

The third gate is a measurement and not a feeling. Give a single agent the same number of tokens, and compare.

---

## 10. Make it run

The three scripts in the [code panel](codebox) call no model. In the output of `awkward_workers.py`, look for the rows in which no failure is seen.

## Case file: 240 listings before Friday

This publisher and its island are invented. The rules come from this post.

You work for a publisher of travel guides. A new edition goes to print on Friday, with 240 listings: restaurants, museums, mountain huts. For each one, somebody has to look up whether opening hours, prices and phone numbers are still right. A lead and four workers do it, and each worker takes one region.

A listing takes one minute. Planning and merging take five minutes each. On Monday the first run needs 190 minutes, against 240 for one agent. The reason is easy to find: the old town has 180 listings, and the other regions have 25, 20 and 15.

> **Case question 1.** You would like the list within 75 minutes. What do you change?
>
> - **A.** Eight workers, two for each region.
> - **B.** Four workers with 60 listings each, whatever the region.
> - **C.** A faster model for the lead.

<details>
<summary>Check your answer</summary>

**B.** Four equal pieces take 60 minutes, plus 10 for the lead, so 70 in all. With eight workers, the two in the old town still have 90 listings each, which makes 100 minutes, and six others wait for them. The lead accounts for only 10 of the 190 minutes.

</details>

On Tuesday the new run ends with gaps, after one retry for each. Twelve restaurants could not be checked, and neither could the emergency phone numbers of three mountain huts.

> **Case question 2.** What should happen to the gaps?
>
> - **A.** Print all fifteen with the note "not confirmed".
> - **B.** Stop the edition until everything is confirmed.
> - **C.** Print the restaurants with a note, and give the three huts to an editor before print.

<details>
<summary>Check your answer</summary>

**C.** The policy follows from the work, and one run can contain two kinds of it. A restaurant with unconfirmed hours is a thinner answer, and the note is honest. A wrong emergency number can hurt somebody, and a note does not help a person on a mountain. Stopping everything for twelve restaurants costs more than it protects.

</details>

On Wednesday a salesperson calls. Their system has twelve agents, uses eight times the tokens of yours, and "finds three times as many errors as a single agent".

> **Case question 3.** What do you ask for first?
>
> - **A.** The same comparison on your listings, with a single agent that may spend as many tokens.
> - **B.** A trial with 24 agents, to see whether the gain keeps growing.
> - **C.** The names of other publishers who use it.

<details>
<summary>Check your answer</summary>

**A.** The claim compares a large budget with a small one. Checking listings does divide well, so the team may really be better. But until both sides spend the same, you cannot tell whether you would be buying twelve agents or eight times the tokens, and the tokens you can buy without them.

</details>

<details>
<summary>Close the case</summary>

Four workers read, 60 listings each, and each returns the names of the listings that it checked. Code compares them with the list, so that an empty report cannot pass for "nothing has changed". One agent enters the corrections, because place names and price symbols have to look the same on every page.

On Thursday the editor rings the three huts, and one number has changed. The guide goes to print on Friday, with twelve small notes. The salesperson has promised to send the comparison.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Adding agents by default, or comparing a team with a single agent that may spend less.
2. Letting several agents write what has to agree, and trusting a clean merge.
3. Counting workers instead of looking at the slowest one.
4. Starting all calls at once, and so paying for a cache that nobody reads.
5. Having no failure policy, or one that never hears about empty, wrong and missing answers.
6. Retrying a worker that has already written something.

---

## Further reading

- Kim et al., ["Towards a Science of Scaling Agent Systems"](https://arxiv.org/abs/2512.08296) (2025, revised April 2026): one agent against four kinds of team, on matched reasoning budgets.
- Tran and Kiela, ["Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets"](https://arxiv.org/abs/2604.02460) (2026), and Khatua et al., ["CooperBench"](https://arxiv.org/abs/2601.13295) (2026): the case against, for reasoning and for code.
- Hadfield et al., ["How we built our multi-agent research system"](https://www.anthropic.com/engineering/multi-agent-research-system) (Anthropic, 13 June 2025): the case for, with its price. In the company's data, agents use about 4 times the tokens of a chat, and multi-agent systems about 15 times.
- Walden Yan, ["Don't Build Multi-Agents"](https://cognition.com/blog/dont-build-multi-agents) (12 June 2025) and ["Multi-Agents: What's Actually Working"](https://cognition.com/blog/multi-agents-working) (22 April 2026).
- Schluntz and Zhang, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 19 December 2024): workflows, agents, and the patterns of Section 2.
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub): a reading list with a section on orchestration.
- [Isolate strategies](ctx-013) in *Context Engineering*: the contract for a sub-agent, and the sums for long loops.

---

## What to read next

- **[Post 17 - Parallel agents on a shared repo: worktrees and task-claiming](hrn-017):** what it takes when many agents do have to write.
- **[Post 20 - The SDK and framework landscape: Agent SDK, LangGraph, and peers](hrn-020):** how the shipped kits package sub-agents and handoffs.
