# 10 - Continual learning and the ratchet: every mistake becomes a rule

> **TL;DR.** The model forgets everything between sessions. The harness around it can learn, by writing each lesson into a file that the next session reads. The habit of turning mistakes into rules is called the **ratchet**, and in this post we build it and run it. The awkward part comes afterwards: the file grows, some of its rules are wrong, and nothing in the loop ever asks whether a rule is still true.

![One failure, a merged pull request with a commented-out test, leads to three cards: a memory-file line in AGENTS.md, marked as a request to the model; a pre-commit hook that greps the diff for skip markers, marked as code; and a reviewer sub-agent that flags commented-out tests as a blocker, marked as another model's judgement.](diagrams/01-ratchet-mechanism.svg)

*One failure, three answers to it. Only the hook in the middle does not depend on a model.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **The learning happens in a file.** The weights stay as they are. A memory file, such as `AGENTS.md` or `CLAUDE.md`, carries lessons from one session to the next.
- **A line in that file is a request.** In a study of real commits, about half of the instructions that could be checked were followed every time, and more than a third never. A hook is code, and it blocks what its pattern matches.
- **The file steers an agent, and it need not make it more successful.** In one benchmark, files written by developers changed the share of solved tasks by an amount that could be chance.
- **Not every failure earns a rule.** It should have come back, be expensive to learn again, and apply beyond one task.
- **A person checks the cause first.** A wrong diagnosis becomes a wrong rule, and nothing inside the loop removes it.
- **Prune.** With an outdated line in the file, two agents followed the file against the code in 90% of their choices.
- **A silent hook proves nothing.** The rule may work, or the danger may be long gone.

**Have ten minutes?** Read [Section 4](#4-the-ratchet-one-failure-three-constraints) for the ratchet, [Section 7](#7-a-ratchet-only-climbs-if-the-steps-are-real) for wrong rules, and [Section 9](#9-when-memory-becomes-clutter) for pruning.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 08 - State and the filesystem: durable memory and git as state](hrn-008).
>
> **Safe to skip?** You can skip this post if you can already keep a memory file to a checklist, decide which of the ratchet's three teeth a failure earns, and say why a rule needs a reviewed cause and a note of its origin.
>
> **After reading, you will be able to:**
>
> - Keep a memory file that the harness reads at every session start, write each line so it can be enforced, and price what carrying it costs.
> - Turn one failure into the ratchet's three teeth, a memory-file line, a hook and a reviewer check, and decide which of them the failure earns.
> - Promote an observation to a rule only when it passes the three tests, with a reviewed root cause and a provenance note.
> - Prune a memory file of obsolete, contradictory and redundant rules, and read a rule's hook firing rate after it lands.
> - Run the companion's `Ratchet` and show the fix landing only after the rule exists, within one run and across sessions.

---

## 1. Stateless model, learning harness

Above the coffee machine in an office hangs a notice. It began as one line: "Please empty the drip tray." After a small flood came "Do NOT use the blue sponge." After a power cut came a line about the toaster. There are 23 lines now, four of them in capitals. The blue sponge was thrown away years ago, and nobody dares to cross it out, because there must have been a reason. Nobody reads the notice either.

An agent can learn from its accidents in the same way, and its notice can go the same way.

The model itself learns nothing on the job. It keeps nothing between calls ([post 03](hrn-003)), and its weights do not change while it works. When an agent "learns from experience", the *harness* has written something down and reads it out again next time.

[Post 08](hrn-008) gave us files on disk, and its handoff file carries the state of *one* long job. Here we carry lessons *across* jobs. That is component 05 of [post 02](hrn-002)'s map, memory. (*Context Engineering* sorts memory into kinds in [memory systems](ctx-016). Rules that a team writes and reviews go into a file like the one below, and not into a memory store.)

---

## 2. The memory file: read every session

A **memory file** is a text file that the harness puts in front of the model when a session starts. It holds the project's conventions and its hard-won lessons: the package manager, the test command, the mistakes not to repeat.

[`AGENTS.md`](https://agents.md) is the form that many tools share. Its site calls it "a README for agents" and reports it "used by over 60k open-source projects". Codex, Jules, Cursor, Aider and others read it. Claude Code has its own `CLAUDE.md`. By default it reads `AGENTS.md` only where there is no `CLAUDE.md` ([memory page](https://code.claude.com/docs/en/memory), checked on 23 December 2026). [The system prompt as software](ctx-014) in *Context Engineering* shows how such files combine.

Addy Osmani calls the file "the single highest-leverage configuration point, because it lands in the system prompt every turn" (["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/), 19 April 2026). In Claude Code it arrives as a user message right after the system prompt. The effect on the bill is the same: it stands ahead of your first request and is sent with every call.

### Does it help?

> **Predict first.** Researchers gave four coding agents 138 real tasks from 12 repositories, once with the memory file that the developers had written, and once without it. What happened to the share of solved tasks?
>
> - **A.** It rose clearly, because the agents knew the project.
> - **B.** It hardly changed, and the runs became more expensive.
> - **C.** It fell clearly, because the agents ignored the files.

<details>
<summary>Check your prediction</summary>

**B.** The success rate rose by 2.4% on average, a difference that may well be chance (p = 0.21), and it rose for every agent except Claude Code. Files that a model had generated did slightly worse than no file, which may be chance too, and clearly worse than the developers' files (p = 0.038). Costs rose by up to 19% with the developers' files, and by 23% on average with generated ones. C is wrong because the agents did follow the files. They tested more and explored more, as they were told.

</details>

That is the strongest evidence we found *against* a careless memory file (Gloaguen et al., [2026](https://arxiv.org/abs/2602.11988); Python tasks only). Agents used the package tool `uv` 1.6 times per task when the file named it, and almost never otherwise. The authors advise writing down only what the repository does not already say.

A smaller study looks kinder. With an `AGENTS.md`, Codex needed 28.64% less time at the median and 16.58% fewer output tokens, on 124 small pull requests (Lulla et al., [2026](https://arxiv.org/abs/2601.20404)). Whether the results were correct was not evaluated.

> **Tip.** Claude Code's `/init` writes a first memory file for you. Take it as raw material, and delete whatever the agent can see for itself, such as the list of folders. What should stay is what the code does *not* show: a decision, a trap, a command.

### What a line actually costs

Take 40 lines of about 20 tokens each (both illustrative), so $40 \times 20 = 800$ tokens. Claude Opus 5 charges 5 dollars per million input tokens, and 0.50 dollars for tokens read from the cache ([pricing page](https://platform.claude.com/docs/en/about-claude/pricing), checked on 23 December 2026). At 100 calls a day, [`line_cost.py`](codebox) gets this for a year:

| All 36,500 calls | Price of one call | A year |
|---|---|---|
| read the file from the cache | $0.0004 | $14.60 |
| pay the full input price | $0.0040 | $146.00 |

Newer Opus models are cheaper: on Opus 5.6, input costs 4 dollars and a cache read 0.20. So the fortieth line is not expensive in money. ([Post 23](hrn-023) prices whole runs.)

The scarcer good is **attention**, as for everything in the window ([post 09](hrn-009)): "Every line is competing for attention, and more rules make each rule matter less" (Osmani). Is that measured? Partly. When 20 models of 2025 had to work a list of given words into a report, the best two stayed near perfect up to 150 words or more. At 500, the best score was 68% (Jaroslawicz et al., [2025](https://arxiv.org/abs/2507.11538)). In the study of 138 tasks, on the other hand, the length of the file made no visible difference, and those files had 641 words on average.

---

## 3. Earn each line: a checklist, not a manual

Osmani's advice fits on the notice itself: "Pilot's checklist, not style guide", and "Earn each line. Rules should trace to a specific past failure or a hard external constraint." In practice:

- **Every line has a story.** "Use `uv`, not `pip`" is there because an agent once used `pip` and broke the lockfile, the file that fixes the exact version of each package.
- **Keep it short.** Claude Code's page says to aim for under 200 lines, because longer files "reduce adherence". The company [HumanLayer](https://www.humanlayer.dev/blog/writing-a-good-claude-md) keeps its own under sixty. These are recommendations and not measured limits.
- **Prefer rules that something can check.** A rule that lives only in the file can drift. That is the *silent drift* of [post 05](hrn-005).

### What a followable rule looks like

Of the rules for writing rules in [the system prompt as software](ctx-014) in *Context Engineering*, three matter most here:

- **Say what to do.** "Don't use pip" leaves the agent to guess the alternative, and it will guess something.
- **One idea per line.** Three rules in one line get followed in part, and nobody can tell which part.
- **Be specific enough to check.** "Write good tests" can be neither kept nor broken in a way that anyone could show.

The last point gives a test for each line: **could code, or at least a second reader, tell that it was broken?** If not, it is advice. Advice goes into a skill or a document that the agent opens when it needs it ([post 07](hrn-007)).

### The same file, before and after

Here is a memory file that has become a style guide (the project is invented):

```markdown
# Project rules
- Write clean, idiomatic code.
- Prefer good test coverage.
- Use uv, not pip, and run the typechecker before committing, and keep commits atomic.
- Don't break the build.
```

And here is the same file after some work:

```markdown
# Project rules
- Use `uv add` to add a dependency; the lockfile is authoritative. [#412, 2026-05-02]
- Every new module ships with a test file. [#377, 2026-05-19]
- Run `mypy src/` before committing; a failing typecheck blocks the commit. [#431, 2026-06-01]
- Never comment out tests; delete them or fix them. [#455, 2026-06-08]
```

The first two lines were advice, and one of them came back as a rule that can be checked. The third held three rules. Two got lines of their own, and the one about commits went, because nobody could name a failure behind it. Each line now ends with its **provenance**, the issue and the date that it came from. That note will matter on the day somebody wants to delete the line.

---

## 4. The ratchet: one failure, three constraints

A ratchet is a wheel that turns one way and does not slip back. Osmani uses the word for a habit: when the agent fails, repair the damage, and then change the harness so that the same mistake becomes less likely. His section is called "The ratchet: every mistake becomes a rule".

In his example the agent ships a pull request (PR) with a commented-out test, and he merges it by accident. Three things follow: "The next version of my `AGENTS.md` says 'never comment out tests; delete them or fix them.' The next version of my pre-commit hook greps for `.skip(` and `xit(` in the diff. The next version of my reviewer subagent flags commented-out tests as a blocker."

We call these the three **teeth** of the ratchet:

| Tooth | What it is | Who decides |
|---|---|---|
| **Memory-file line** | a request, read at the start of a session | the model, each time |
| **Hook** | code that runs at a fixed point, here before each commit ([post 13](hrn-013)) | the code, for whatever its pattern matches |
| **Reviewer check** | an instruction to a second agent that reads the work ([post 12](hrn-012)) | another model |

How much is a request worth? Voria et al. ([2026](https://arxiv.org/abs/2611.13709)) checked 2,053 instructions from real memory files against commits made by agents. 54.4% were followed in every commit they applied to, 37.3% in none. Read this as a rough signal. The checks were scripts, and in a sample three in ten measured something other than the instruction. Half of the instructions had three commits or fewer behind them. Claude Code's page says it plainly: such files are "context, not enforced configuration", and to block something you need a hook.

> **Find the mistake.** "The hook is code," says a colleague, "so commented-out tests are now impossible." The hook searches the change for the texts `.skip(` and `xit(`. What gets past it, and what does it block by accident?

<details>
<summary>Show the mistake</summary>

**A hook enforces its pattern and not your intention.** A test that is turned into a comment contains neither text, so the very failure that started all this gets past. That one is left to the line and the reviewer. And `process.exit(1)` contains `xit(`, so an honest change is blocked. Try every hook on the failure it is meant for, and on ordinary work.

</details>

> **Watch out.** A git pre-commit hook can also be skipped with `git commit --no-verify`, and an agent with a shell can type that. Run the same check again where the agent has no say, for example on the server before a merge.

### Staging a rule, in code

An agent should not write its own standing orders unseen. So [`propose_rule.py`](codebox) puts a new rule into a waiting room, `AGENTS.proposed.md`. A person moves it into the real file, or doesn't.

```python
def propose_rule(cwd: str | Path, rule: str, why: str, check: str) -> None:
    """Stage a rule for review, with a note of the check that should stand behind it.

    The rule lands in a staging file; a person moves accepted lines into AGENTS.md.
    ``why`` is the provenance: the failure it came from, with a date or issue id.
    ``check`` is only written down here. Somebody still has to build it.
    """
    proposed = Path(cwd, "AGENTS.proposed.md")
    with proposed.open("a", encoding="utf-8") as f:      # a person reviews this
        f.write(f"- {rule} [{why}]\n")

    enforce = Path(cwd, ".checks", "enforce.txt")
    enforce.parent.mkdir(parents=True, exist_ok=True)
    with enforce.open("a", encoding="utf-8") as f:       # a to-do list for hooks, not a hook
        f.write(f"{check}\n")
```

For Osmani's example, the script prints both new lines and then `AGENTS.md unchanged: True`. Note what it does not do: the second file only *describes* a check, and nothing is enforced yet.

### The companion's `Ratchet`

The project of [post 26](hrn-026), which the scripts call "the companion", has a small class named `Ratchet`: a list of rules, and optionally a file. After a failed attempt, the project's driver calls `learn(rule)` with a rule made from the test report. The method adds the rule to the list and the file, unless exactly the same text is already in the list. Before each attempt, the generator receives all rules under the heading "Learned rules (do not repeat past mistakes):".

[`ratchet_demo.py`](codebox) gives this class a scripted "model". It writes the wrong code until a rule about its task is in front of it:

```python
def generator(task, feedback, memory):
    """The scripted model: wrong until a rule about this task is in its context."""
    path, _, _, good, bad = TASKS[task.name]
    return {path: good if f"[{task.name}]" in memory else bad}
```

With learning on, attempt 1 fails, the rule is written, and attempt 2 passes. With learning off, all three attempts make the same mistake. That shows only that the plumbing works. The script ignores the test report that each retry receives. A real model would use it, and would follow rules less neatly.

<details>
<summary>Show the script's output, part 1</summary>

```text
Part 1: one task, the same generator, two runs (max_attempts=3)
  run 1, the ratchet learns (learn_after=1)
    attempt 1  fail
    attempt 2  pass
    stop reason: spec_complete; rules learned: 1
  run 2, learning switched off (learn_after=4)
    attempt 1  fail
    attempt 2  fail
    attempt 3  fail
    stop reason: task_failed; rules learned: 0
  the memory file after run 1, AGENTS.rules.md:
    [add] previously failed: add(2, 3) == -1, expected 5
  learn() on the same rule again returns False
```

</details>

The rule it learned reads `[add] previously failed: add(2, 3) == -1, expected 5`. That records an accident and does not say what to do instead. The class is the mechanism without the discipline: it writes straight to its file, with no reviewer. It does not notice contradictions, and two reports that differ in one number become two rules. It also never opens its file to read. A harness that wants yesterday's rules has to load them and pass them in.

---

## 5. Which teeth a failure earns

If each failure gets all three teeth, the file soon fills with rules about one folder. Two questions sort them. **Can code detect the violation? And does the rule matter for every task, or only for some?**

| Can code detect it? | It matters for | What it earns | Why |
| --- | --- | --- | --- |
| Yes | every task | memory line **and** hook | The line prevents some cases, and the hook catches those that its pattern covers. |
| Yes | some tasks | hook only | Other tasks should not have to read it. The hook's message explains the rule when it is needed. |
| No | every task | memory line **and** reviewer check | Nothing can block it, so expect drift, and let somebody else look. |
| No | some tasks | neither: a skill or a document | It is advice. Load it when the task calls for it ([post 07](hrn-007)). |

The second row is where files grow fat. A rule for the payments folder is a *real* rule, so it feels as if it belongs in the file. Thirty such rules later, every session reads about payments. "Real" and "always relevant" are different things, and only the second buys a line.

> **Good to know.** Some tools have a place between the two. In Claude Code, a file in `.claude/rules/` with a `paths` entry is loaded when the agent opens a matching file. That scopes the request. It is still a request.

---

## 6. Promotion: from observation to rule

How does an observation become a rule at all? A lesson can live on one of three levels, and each has its price:

| Level | Where it lives | How long | What it costs |
| --- | --- | --- | --- |
| Scratchpad | a working file of the session ([post 08](hrn-008)) | until the session ends | nothing, unless the agent opens it |
| Handoff file | the note for the next session ([post 08](hrn-008)) | one handover | every call of one session |
| Memory file | `AGENTS.md` | until somebody deletes it | every call of every session |

**Promotion** moves a lesson up. It should pass three tests:

- **It came back.** One event is an anecdote. Claude Code's page also says to add a line when "Claude makes the same mistake a second time".
- **It is expensive to learn again.** If an error message teaches it in thirty seconds, let the error message do it. If it cost an hour on a wrong path, write it down.
- **It applies beyond its task.** "The invoice service's tests need the clock frozen" is a rule. "Task 218 needed the clock frozen" is a diary entry.

So "every mistake becomes a rule", like Osmani's single pull request, is a good slogan and a bad automatic process. In doubt, leave the lesson one level down. It costs nothing there, and if it matters, it will come back. A line in the file is much harder to get rid of, as every reader of the coffee notice knows.

> **Tip.** The exception is a mistake that you cannot afford twice. If the agent has deleted a database, do not wait for the second one. Take away its right to do so the same day ([post 14](hrn-014)). A pattern that looks for the command can be got round.

---

## 7. A ratchet only climbs if the steps are real

Our ratchet has a dangerous property. Nothing inside the loop ever takes a rule out, so a *wrong* rule lasts exactly as long as a right one.

Wrong rules mostly arrive politely. A test fails because of a race condition, meaning that two things happen in an unlucky order. The agent decides that a mock, a stand-in object in the test, was set up wrongly. It writes a rule about mocks. From now on every session follows a rule that repairs nothing, and the real cause is *harder* to find, because the file already offers an explanation.

How much harm does unchecked memory do? Xiong et al. ([2025](https://arxiv.org/abs/2505.16067)) tested four agents that store past work as examples for later tasks. When everything was stored, right or wrong, all four did worse than with a small fixed set of examples. When only results that matched the correct answer were stored, all four did better. Those were examples and not rules, and most runs used one small model, but we expect the same of rules: the quality of the filter decides. With models as judges, the results were mixed.

Three habits keep the steps real.

**Review the cause, and not only the wording.** Let the agent *propose* a rule and a person accept it. "Is this really why it failed?" takes minutes to ask. *Context Engineering* wants the same for the system prompt ([the system prompt as software](ctx-014)) and for stored rules ([memory systems](ctx-016)), and [post 18](hrn-018) for the specification of a long job.

**Write down why the rule exists.** With an issue number, a later reader can look up the failure and judge whether it can still happen. Without one, nobody knows whether the line holds something up. That is how a blue sponge survives on a notice.

> **Watch out.** An agent that reads web pages *and* writes its own memory can be talked into storing a stranger's instruction, which then returns in every session. That is one more reason for the staging file. [Post 14](hrn-014) comes back to it.

**Let one person own the file.** When three agents work in parallel ([post 17](hrn-017)), each may meet the same failure and word its own rule. If they all write to the staging file, the duplicates and contradictions are sorted out once, at the review.

> **Good to know.** Some tools let the agent write by itself. Claude Code's *auto memory*, on by default in local sessions, stores what the model finds worth keeping, and loads the first 200 lines or 25 KB of its index in each session. These are plain text files, and `/memory` opens them. Read them now and then: nobody approved them.

The picture below puts the steps in order, from the accident to the day the rule leaves.

![Six stages of a rule on one line: a failure; the rule proposed to a staging file; a person accepting the cause; the teeth in place, namely line, hook and reviewer check; the hook's firing rate watched; and the rule pruned. Braces mark earning the rule, the teeth, and watching and pruning. Below, a provenance note runs from the proposal to pruning.](diagrams/02-life-of-a-rule.svg)

*The teeth are one stage of six. The note written with the proposal is what makes the last stage possible.*

---

## 8. Why it is a ratchet: reliability only climbs

Now let's watch the wheel turn. Part 2 of [`ratchet_demo.py`](codebox) runs four sessions, and each adds one new task to the build. One harness reads its rules back from the file at the start of each session. The other starts with an empty list each time.

![Two panels computed by the script over four sessions. Left, failed attempts per session: flat at 1 with the memory file, and 1, 2, 3, 4 without it. Right, bars of the rules read back at session start: 0, 1, 2 and 3.](diagrams/03-ratchet-over-time.svg)

*With the file, each session fails only on the task that is new. Without it, all the old mistakes are made again.*

<details>
<summary>Show the script's output, part 2</summary>

```text
Part 2: four sessions, one new task each
  session  tasks  rules read back  failed, with the file  failed, without
        1      1                0                      1                1
        2      2                1                      1                2
        3      3                2                      1                3
        4      4                3                      1                4
  failed attempts over four sessions: 4 with the file, 10 without
```

</details>

That is 4 failed attempts against 10. The numbers belong to a toy in which each task has one bug and one rule cures it. Take the shape from it and not the size. Note also what did not change: the model is the same in both columns.

The title of this section holds for the toy. In real work, reliability climbs as long as the rules are right and the model follows them. And a rule describes a gap between what *this* model does and what your project needs. Change the model or the project, and some rules lose their reason.

---

## 9. When memory becomes clutter

What happens to a rule that has outlived its reason?

> **Predict first.** The memory file says: "Use `print()` for progress messages." The team has since moved all its code to `logging`, and nobody updated the file. An agent reads the file, opens the code, and writes a new feature. What does it use?
>
> - **A.** `print()`, as the file says, even if it notices the contradiction.
> - **B.** `logging`, because the code shows what the team really does.
> - **C.** Sometimes one and sometimes the other, about equally often.

<details>
<summary>Check your prediction</summary>

**A.** In 40 small test projects built like this, two agents followed the outdated file in 90.1% of their choices. Claude Code pointed out the conflict in 79 of 80 runs, and mostly followed the file all the same. Codex rewrote the working code to match the file in 20 of 80 runs, and in 17 of those the project's own tests then failed (Xu and Wu, [2026](https://arxiv.org/abs/2610.30571)).

</details>

So an old line is worse than a wasted line. The better the agent obeys, the more it costs. In the same study, one sentence in the user's own file, that existing code wins over documentation, turned the result round: 91.4% then followed the code. That helps with conventions which the code shows. It does not replace the pruning:

- **Remove what no longer applies.** The convention has changed, so the line goes, and its hook goes with it.
- **Settle contradictions.** If two lines disagree, "Claude may pick one arbitrarily", says Claude Code's page. Write one line.
- **Demote the special cases.** They go back down a level.
- **Retire what a better model no longer needs.** Osmani: "You only remove them when a capable model has made them redundant." He quotes Anthropic, "every component in a harness encodes an assumption about what the model can't do on its own", and adds in his own words that when the model gets better at it, the component "becomes load-bearing for nothing and should come out".

The first three depend on somebody noticing. The last has a date: the day you change the model. [Post 04](hrn-004) looks for a gap in the harness before it buys a bigger model. After the purchase, look the other way: take a rule out, run the old failure again, and see whether the new model still needs it.

---

## 10. Watching a rule after it lands

A hook can tell you how its rule is doing. Let it count each time it blocks something, under the rule's id ([post 21](hrn-021)).

**A hook that fires all the time** says that the line is not working. The rule is being enforced and not followed, and each block costs the agent another try. Rewrite the line, or look whether the pattern catches honest work.

> **Find the mistake.** "The hook for rule 31 has not blocked anything in 400 runs," says a report. "The rule is dead weight. We delete the line and the hook." What does the author not know?

<details>
<summary>Show the mistake</summary>

**Why it is silent.** Perhaps the situation no longer arises. Perhaps the agent reads the line and behaves, and then you would be removing the thing that works. Or the pattern never matched anything. The counter looks the same in all three cases. The provenance note leads you to the old failure, and you can test whether it still happens without the line.

</details>

### When to edit the file

Prices speak for editing between sessions. The file stands near the front of the request, and a change loses what stands behind it in the cache ([post 07](hrn-007)). If your harness reads the file again before each call, a new rule in the middle of a run means that the conversation behind it is stored again. With Claude Opus 5 that costs 1.25 times the input price, where reading it would have cost 0.1 times ([prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)). Between two sessions the stored copy, which lives for five minutes by default, has often expired anyway.

Claude Code avoids this in another way: it reads your main `CLAUDE.md` when the session starts and keeps that version. Your edit costs nothing, and it also does nothing [until you restart, clear or compact](https://code.claude.com/docs/en/prompt-caching). Either way, collect the changes and make them at the review.

---

## 11. Make it run

The three scripts are in the [code panel](codebox) and run offline. `ratchet_demo.py` uses the project of [post 26](hrn-026) unchanged. The other two are [`line_cost.py`](codebox) and [`propose_rule.py`](codebox).

## Case file: the wheels on shelf nine

The dairy below is invented, and so are its numbers. The rules come from this post.

A cheese dairy ripens 1,400 wheels in two cellars. Each morning an agent writes the care plan: which wheels to turn, which to brush, which to wash with brine. People carry it out. You own the agent's memory file, and today three things lie on your desk.

> **Case question 1.** The staging file holds a proposal: "Wash every wheel twice a week. [cracked rinds, shelf 9]". It has happened once, to three wheels. The maintenance log says that the humidifier above shelf 9 was off that weekend. What do you do?
>
> - **A.** Accept it, because one more line costs almost nothing.
> - **B.** Accept it together with a hook, so that it is really followed.
> - **C.** Leave it out, keep a note, and have the humidifier seen to.

<details>
<summary>Check your answer</summary>

**C.** It happened once, and the log offers a better cause. The rule would change the care of 1,400 wheels to repair one machine, and the next person with cracked rinds would look at the washing. Answer B makes a wrong rule harder to disobey.

</details>

> **Case question 2.** Twice this month the plan sent wheels younger than ten days to the brine, which ruins their soft rind. Every plan contains young wheels, and the age of each is in the records. What does this failure earn?
>
> - **A.** A line in the file, and a check in code that rejects such a plan before it is printed.
> - **B.** A line in the file, in capitals and with the word "never", at the very top.
> - **C.** A second agent that reads each plan and looks for anything unusual.

<details>
<summary>Check your answer</summary>

**A.** It came back, it is expensive, and it concerns every plan. A program can compare an age with ten, so let it. Capitals leave it a request. A second agent may well notice, but why pay for an opinion where a comparison decides?

</details>

> **Case question 3.** An older line says: "Turn the wheels in cellar B every day. [damp floor, spring]". A hook rejects plans that skip a day. In September the cellar got a new floor and ventilation, and the cheesemaker now turns every third day. The hook has never fired. The staff cross out the extra work by hand. What now?
>
> - **A.** Keep both, because a hook that never fires shows that the rule is working.
> - **B.** Ask the cheesemaker, then replace the line and the hook together.
> - **C.** Add a line at the end: "In cellar B, every third day is enough."

<details>
<summary>Check your answer</summary>

**B.** The agent obeys perfectly, and the rule is wrong. That is why the hook is silent. The note names the reason, a damp floor, and the floor is gone. With answer C, two lines contradict each other, and if the agent follows the new one, the old hook rejects the correct plan.

</details>

<details>
<summary>Close the case</summary>

The humidifier is repaired, and the proposal becomes a dated note. If rinds crack again with the machine running, you have a second case and a real question. The check for young wheels is tested on this month's two bad plans before it goes live. Cellar B gets its new line and its new hook in one change, between two plans, with the cheesemaker's name and the date behind it. The file is one line longer than yesterday, and nobody has to cross anything out.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Expecting a line in a file to be obeyed because it is written in capitals.
2. Making a rule out of a single event, or out of a cause that nobody has checked.
3. Trusting a hook without trying it on the failure that it was built for.
4. Writing a rule without its story, so that nobody dares to delete it.
5. Letting an outdated rule stand, and reading a silent hook as proof that it works.

---

## Further reading

- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): the ratchet, the commented-out test, and when to add and remove a rule.
- Agentic AI Foundation, under the Linux Foundation, ["AGENTS.md"](https://agents.md): the shared format, and the tools that read it.
- Anthropic, ["How Claude remembers your project"](https://code.claude.com/docs/en/memory): `CLAUDE.md`, scoped rules and auto memory.
- Gloaguen et al., ["Evaluating AGENTS.md"](https://arxiv.org/abs/2602.11988) (2026), and Lulla et al., ["On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents"](https://arxiv.org/abs/2601.20404) (2026): two measurements that point in different directions.
- Voria et al., ["Do They Do as They Are Told?"](https://arxiv.org/abs/2611.13709) (2026), and Xu and Wu, ["Stale Instruction Files Override the Code in Coding Agents"](https://arxiv.org/abs/2610.30571) (2026): which instructions are followed, and what happens when they are out of date.
- Jaroslawicz et al., ["How Many Instructions Can LLMs Follow at Once?"](https://arxiv.org/abs/2507.11538) (2025), and Xiong et al., ["How Memory Management Impacts LLM Agents"](https://arxiv.org/abs/2505.16067) (2025): the length of a list of instructions, and the price of remembering everything.
- [The system prompt as software](ctx-014) and [memory systems](ctx-016) in *Context Engineering*: writing and reviewing rules, and the kinds of memory.
- ai-boost, ["awesome-harness-engineering"](https://github.com/ai-boost/awesome-harness-engineering) (2026): a reading list with a part on memory and state.

## What to read next

- **[Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011):** a check on the loop's exit, for mistakes that no rule has foreseen.
- **[Post 13 - Hooks and deterministic enforcement: guardrails as code](hrn-013):** how to build the second tooth.
