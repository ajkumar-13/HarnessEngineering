# 12 - Planner, generator, evaluator: separating the roles

> **TL;DR.** Some work has no test, and then somebody has to judge it. In this post we split one agent into three roles: a **planner** that says what "done" means, a **generator** that does the work, and an **evaluator** that grades it against what was agreed. We build the loop, read what the published version cost, and look at which verdicts are facts and which are a second model's opinion. One mistake goes straight through all three roles, and it is made before any work begins.

![Three role cards: the planner, which never sees the work; the generator, which writes only the artefact; and the evaluator, inside a registry with read_file only, which is not given the generator's reasoning. A contract of six criteria sits between them; NEEDS_WORK goes back to the generator and PASS leads to accepted.](diagrams/01-three-roles.svg)

*Three roles and one piece of work. The evaluator holds the contract and the work, and not the reasoning behind the work. Its list of tools has nothing that writes.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Models tend to go easy on what they have just made.** In one study, asking in the same conversation raised a model's marks for its own code, and most of all for code that was wrong.
- **Agree on "done" before the work starts.** This agreement is the sprint contract. Whatever code can check, code should check, and only the rest goes to a judge.
- **A separate evaluator is independent only in part.** It has its own context. If it runs on the same model, it shares that model's blind spots.
- **The evaluator is not an oracle.** In one small experiment, a fresh reviewer found 27% of the planted errors.
- **Leave out the writing tools.** An evaluator that has them may repair the work, and then nobody has checked it. A shell counts as a writing tool.
- **Nothing in the pattern compares the contract with the task.** A person should.
- **It is expensive.** In the one published comparison, three roles cost about 22 times as much as one agent, and they built a larger program.

**Have ten minutes?** Read [Section 3](#3-sprint-contracts-agree-done-before-the-work) for the contract, [Section 8](#8-nobody-is-checking-the-planner) for the hole in the pattern, and [Section 9](#9-the-cost-of-the-extra-roles) for the bill.

</details>

> **Before you start.** We stay inside *one* task with one result. Several agents with tasks of their own are the subject of [post 16](hrn-016).
>
> **Prerequisites:** [Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011), the verification loop, choosing the cheapest check, and why a model's review of its own work is not a gate.
>
> **Safe to skip?** You can skip this post if you can already say in which respects an evaluator is independent and in which it is not, freeze a contract before the first attempt with each criterion sent to its cheapest check, and name what nothing in the pattern checks.
>
> **After reading, you will be able to:**
>
> - Separate the author of a piece of work from its grader, and say what each of the three roles reads, writes and never sees.
> - Write a sprint contract that fixes done before generation starts, and route each criterion to the cheapest verifier that can settle it.
> - Design against the evaluator's own biases, give it tools to gather its own evidence, and enforce its read-only boundary in its tool registry.
> - Explain why nothing in the pattern checks the planner, and put the missing check on the contract.
> - Price three roles against one agent, and decide when a single agent with a test suite is enough.

---

## 1. Why self-evaluation is biased

You have built a bookcase. It took two weekends of measuring, sawing and sanding, and from the sofa it is perfectly straight. Then your neighbour comes round, takes a marble out of a pocket and sets it on the middle shelf. The marble rolls off to the left.

There is nothing wrong with your eyes. They just know how much work it was. The marble doesn't.

[Post 11](hrn-011) was about marbles: a test passes or it fails, whoever wrote the code. But much of what an agent makes has no test. Is this design sound? Is this summary faithful? For those questions you need the neighbour, somebody who can judge and who did not build the thing. The obvious mistake is to ask the model that has just done the work, in the same conversation.

> **Predict first.** A model writes a code patch. It is asked how correct the patch is, once in the same conversation and once in a new one. The model and the patch are the same both times. How do the marks in the same conversation differ?
>
> - **A.** Hardly at all, because nothing about the code has changed.
> - **B.** They are higher, above all for the patches that are wrong.
> - **C.** They are lower, because the model still remembers its doubts.

<details>
<summary>Check your prediction</summary>

**B.** For one model in the study's coding test, marks given in a new conversation separated good patches from bad ones almost perfectly: 0.99 on a scale where 1 is perfect and 0.5 is a coin toss. Asked as a follow-up question, the same measure fell to 0.92, and to 0.89 when the model gave its mark in the same answer as the code. Wrong patches gained most.

</details>

The study behind this (Khullar et al., ["Self-Attribution Bias"](https://arxiv.org/abs/2603.04582), March 2026) saw the effect in all ten models it tried, though not in every setting. Telling a model "you wrote this" did little. What mattered was that the work stood in the conversation as its own. The prompts were simple, and long agent runs were not tested.

People who build such systems see the same. Asked to evaluate their own work, agents "tend to respond by confidently praising the work", even when a person finds it mediocre, writes Prithvi Rajasekaran of Anthropic's Labs team (["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps), 24 March 2026). The article adds that "tuning a standalone evaluator to be skeptical turns out to be far more tractable than making a generator critical of its own work". That is experience and not a measurement.

There is evidence on the other side too. In a small experiment, Claude Opus 4.6 searched 30 texts and programs for 150 planted errors. A fresh session did hardly better than one review in the original session. A fresh session that was also shown the original request did a little worse.

That difference may be chance. The fresh session was clearly ahead only of a *second* look in the old one (Song, ["Cross-Context Review"](https://arxiv.org/abs/2603.12123), 2026: one author, no peer review, partly unverified records, reviews in different languages). A separate context is a default, not a cure.

### Where the pattern comes from

Anthropic's harness of November 2025 had two agents, one to set up the project and one to write the code. Against features marked as done too early, it gave the coding agent a list of features and one instruction: "Self-verify all features" (Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)). Four months later, Rajasekaran's generator still checked its own sprints, but the grade came from a separate agent.

The idea comes from generative adversarial networks (GANs), in which one network makes images and another tries to spot the fakes. Addy Osmani calls the result "GANs for prose" (["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/), 19 April 2026). The comparison breaks at one point. In a GAN the second network is trained along with the first. Our evaluator learns nothing during the run, so somebody has to write its standard down.

---

## 2. The three roles

Rajasekaran's planner "took a simple 1-4 sentence prompt and expanded it into a full product spec". For a program that makes retro games, that came to sixteen features in ten sprints. The generator built one feature at a time. The evaluator clicked through the running program in a browser and graded what it found.

In general terms, the **planner** divides the task and drafts the **acceptance criteria**, the list of things that must be true at the end. Planning first is also the remedy for one-shotting ([post 05](hrn-005)). The **generator** alone writes the **artefact**, the thing being made. The **evaluator** grades it and returns `PASS`, or `NEEDS_WORK` with the failures named.

What a role is *not* given matters as much as what it gets:

| Role | Reads | Writes | Never sees |
| --- | --- | --- | --- |
| Planner | The task as stated, and the repository it lands in | The plan and the numbered acceptance criteria | The work, which does not exist yet |
| Generator | The plan, the contract, and the last report | The artefact, and nothing else | The evaluator's reasoning, beyond the report |
| Evaluator | The contract and the finished work | PASS or NEEDS_WORK, and a report | The generator's plan of attack and chain of thought |

The last row carries the pattern. If generator and evaluator share a conversation, "now grade the work" is self-critique with an extra step.

> **Watch out.** A subagent that starts with a *copy* of the maker's conversation looks separate and isn't. It has read every excuse. The first attempt may then pass suspiciously often, and the faults turn up later, in review.

### What "independent" covers

An evaluator like this is often called independent. Of what?

- **Of the conversation: yes,** if the harness passes on the contract and the work and nothing else. That is decided in code. One channel stays open, because the work can speak for itself: a comment such as `# edge cases checked` is part of the file.
- **Of the model: only if you choose another one.** With the same model in both roles, your neighbour went to the same woodworking class as you, and holds the plank wrong in the same way.
- **Of the contract: no.** The evaluator grades against criteria that may themselves be wrong. We come back to this in Section 8.

So "separate" is the safer word, and we use it from here on.

---

## 3. Sprint contracts: agree "done" before the work

The split works only if the criteria are fixed *before* the work starts. A **sprint contract** is that agreement: what will be built in this round, and how we will tell that it is done.

Who agrees with whom? In Rajasekaran's harness, "the generator and evaluator negotiated a sprint contract" before each sprint. The generator proposed, the evaluator reviewed, and they went back and forth. In a stricter variant the planner drafts and the evaluator agrees. Then the generator cannot soften a criterion in advance. It also cannot warn you that one is impossible.

Either way, the second role should push back on three kinds of criterion: those nobody can measure ("the code is clean"), those that cannot be met as written ("under 100 ms on the free tier"), and those that assume work nobody has planned.

[`three_roles.py`](codebox) plays the stricter variant for one small feature, a `parse()` that reads a two-column export. Scripted stand-ins take the place of the models. The planner drafts seven criteria, and the evaluator refuses one:

```text
evaluator refuses draft criterion 7, 'the code is clean': names nothing observable
contract frozen before attempt 1: 6 criteria, digest 07c1ff17
  1  unit test        parse([]) returns []
  2  unit test        a malformed row raises ValueError naming the row number
  3  schema check     every row matches {"name": str, "amount": int}
  4  annotation check every public function is annotated
  5  script           CHANGELOG.md gains exactly one line
  6  evaluator        the error a user sees is understandable without the source
```

The second column is the useful one. Code settles five of the six, without a model call and with the same answer every time. It is only as good as the check: criterion 2 is tried on a single malformed row. The sixth needs an opinion.

So we send **each criterion to the cheapest check that can settle it**, which is the rule of post 11 applied line by line:

```python
def grade(contract, work, evaluator):
    """Settle every criterion the cheapest way it can be settled."""
    failures = []
    for c in contract.criteria:
        if c.check is not None:              # objective: a test, a schema, a script
            ok, detail = c.check(work)
        else:                                # judged: the only ones worth a model call
            ok, detail = evaluator(c, work)
        if not ok:
            failures.append(f"criterion {c.number} unmet: {detail}")
    return Verdict(accepted=not failures, report="\n".join(failures))
```

This short version has two gaps. An empty contract passes everything, so refuse one. And a check that crashes ends the whole run, so turn a crash into a criterion that is not met.

> **Watch out.** Sending everything to the judge is easier to build, and it costs you twice: the bill grows, and a model's opinion that "the suite passes" can come back as `PASS` while the build server shows red.

![Six contract criteria, each with its verifier, against three attempts, after a draft of seven with criterion 7 refused and the contract frozen as digest 07c1ff17. Attempt 1 leaves criteria 2, 3 and 6 unmet, attempt 2 only criterion 6, and attempt 3 passes all six; the digest is the same each time.](diagrams/02-sprint-contract.svg)

*One contract, three attempts. Criteria 1 to 5 are facts about the checks that were run. Criterion 6 would be a model's opinion, and here a scripted rule stands in for it.*

The **digest** in the figure is a short fingerprint, a hash of the numbered criteria. The script prints it again with every verdict.

> **Find the mistake.** A colleague looks at the three identical digests and says: "So nobody has lowered the bar between the attempts." What could still have been lowered?

<details>
<summary>Show the mistake</summary>

**The digest covers the wording of the criteria, and not the code that checks them.** Somebody could change the test behind criterion 2 so that it always passes, and the digest would stay the same. The script also only *prints* the digest. Nothing stops the run when it changes. A real harness should hash the check files too, compare both hashes before each verdict, and keep all of it where the generator cannot write.

</details>

Real contracts are longer: "Sprint 3 alone had 27 criteria covering the level editor", Rajasekaran reports. At that size it matters whether a judge is asked about all of them or about a few. "Done" now has a meaning that can be checked, which is that the work meets this contract. Whether the contract was right is another question.

---

## 4. Handoffs between the roles

What passes between the roles is written down, as in the handoff file of [post 08](hrn-008): a contract, a piece of work, a verdict. The loop is the one from post 11 with the roles given names:

```python
def run_sprint(planner, generator, evaluator, task, *, max_revisions=3):
    """Plan once, then generate and independently evaluate until the contract is met."""
    contract = planner(task)                        # decompose + acceptance criteria, up front
    feedback, work = None, None
    for attempt in range(1, max_revisions + 2):
        work = generator(task, contract, feedback)  # build to the contract, not to "good enough"
        verdict = evaluator(work, contract)         # SEPARATE agent: grades work vs the contract
        if verdict.accepted:
            return Sprint(work, attempt, accepted=True)
        feedback = verdict.report                   # the named failures, handed back to the generator
    return Sprint(work, max_revisions + 1, accepted=False, report=feedback)
```

`Verdict` holds two fields, `accepted` and `report`. The `evaluator` receives `work` and `contract`, and there is no parameter through which the generator's reasoning could arrive. In the script, `grade` sits behind it, so the judge is asked only about criterion 6. The result:

```text
attempt 1  NEEDS_WORK  digest 07c1ff17  unmet: 2, 3, 6
    criterion 2 unmet: the error for row 2 reads 'not enough values to unpack (expected 2, got 1)'
    criterion 3 unmet: parse returned [{'name': 'bolt', 'amount': '3'}, {'name': 'nut', 'amount': '12'}]
    criterion 6 unmet: the message does not say which row is wrong
attempt 2  NEEDS_WORK  digest 07c1ff17  unmet: 6
    criterion 6 unmet: the message names the row but not what is wrong with it
    evaluator write_file refused: write_file is not in the evaluator's registry
attempt 3  PASS        digest 07c1ff17
sprint accepted: True after 3 attempts; files written: generator 4, evaluator 0
```

Look at attempt 2. Every coded check passes, so a loop with tests alone would have accepted it. The error message that the user gets is `row 2`. That is all it says, and this is the case for paying a judge. (The refused write belongs to Section 7.)

### When the attempts run out

`max_revisions` is exit (2) of [post 03](hrn-003), the iteration cap. Without it, a strict evaluator and a stubborn generator can keep each other busy for a long time. Exit (4), no progress, can be added as in post 11: stop when several reports in a row name the same failures.

What then? You can raise an error, if half-finished work is of no use. You can return the last attempt marked as unaccepted, as `run_sprint` does. Or you can ask a person, because "an evaluator was unsure" is one of the reasons for that in [post 15](hrn-015).

> **Watch out.** The caller has to look at `Sprint.accepted`. Code that takes `Sprint.work` and moves on will sooner or later ship the last failed attempt.

---

## 5. How big is a chunk

`run_sprint` grades once the work is finished. For one function that is fine. For a whole application, a wrong turn in feature two would be found only after features three to ten have been built on it.

The published harnesses answer this in different ways:

- **After every sprint:** Rajasekaran's first version, on Claude Opus 4.5.
- **After every feature:** Anthropic's example code [`cwc-long-running-agents`](https://github.com/anthropics/cwc-long-running-agents), made for an event in 2026 and not maintained.
- **At the end of each building round:** Rajasekaran's later version, on Claude Opus 4.6. The sprints went, and planner and evaluator stayed.

Why remove what had worked? Because "the model's raw capability increased, so the boundary moved outward". For tasks that the newer model did well alone, the evaluator "became unnecessary overhead". At the edge of its ability, it "continued to give real lift". The conclusion: it "is worth the cost when the task sits beyond what the current model does reliably solo".

So the size of a chunk is a trade. Frequent grading costs evaluator calls, and rare grading costs repairs. A good starting point is the one that [post 18](hrn-018) uses for its loops: one chunk is one step that can be verified. A large job then has a list of small contracts, each checked at one go.

> **Tip.** When you change to a newer model, take out one part of the harness at a time and look at the result. Rajasekaran first cut back radically, could not match the old quality, and could no longer tell which part had been holding it up.

Between two chunks, the verdict should survive as a file. In the example code, a small script writes the findings of a `NEEDS_WORK` to `NEXT_FINDINGS.md`, and they are meant to open the next building session.

---

## 6. The evaluator is not an oracle

Suppose the grader is separate. How good is it?

> **Predict first.** Remember the 30 texts and programs with 150 planted errors. A fresh session of the model that wrote them now reviews each one. Leave false alarms aside. What share of the planted errors does one review find, on average?
>
> - **A.** About 80%
> - **B.** About 55%
> - **C.** About 27%

<details>
<summary>Check your prediction</summary>

**C.** On average 27.1% were matched by a finding. (On the F1 score, which also counts false alarms, the fresh session reached 28.6%, one review in the original session 27.1%, a second look there 21.7%, and a fresh session with the request 23.8%.) The best reviewer from another company, GPT-5.4, reached 39.8% with the same prompt. The count was made by a program that compares places and keywords, so it may have missed some correct findings. Even so, an evaluator that says `PASS` has not told you that nothing is wrong.

</details>

Rajasekaran describes the same thing from close by: "Out of the box, Claude is a poor QA agent." It found real problems and then "talk[ed] itself into deciding they weren't a big deal". Reading its logs and rewriting its prompt took several rounds. Some bugs in deeper features still got through.

For *comparing* chat answers, the paper that made the method known found that GPT-4 agreed with people in 85% of the votes without a tie, about as often as people agree with each other (Zheng et al., ["Judging LLM-as-a-Judge"](https://arxiv.org/abs/2306.05685), NeurIPS 2023). The same paper lists the biases of a large language model (LLM) as a judge. Three of the four below come from it:

- **Self-preference.** A judge may favour its own model's output. Zheng et al. saw signs of it and could not establish it with their data. Panickssery, Bowman and Feng ([2024](https://arxiv.org/abs/2404.13076)) measured it on summaries: a model "scores its own outputs higher than others' while human annotators consider them of equal quality".
- **Length bias.** Longer answers look better. When a list was padded with a reworded copy of itself, two of three judges fell for it in 91% of 23 cases, and GPT-4 in 9%. A generator inside a revision loop may drift towards padding if padding gets it through.
- **Position bias.** When a judge compares two answers, the order can decide. Swap them, and see whether the verdict survives.
- **Rubric drift.** The standard moves from one evaluation to the next. A written contract helps, and so do examples with worked-out marks, which Rajasekaran used to reduce "score drift across iterations".

### Would a different model help?

Partly. It removes the preference for one's own text. It does not remove shared mistakes. On a leaderboard of 71 models, two that were both wrong on a multiple-choice question picked the *same* wrong answer about 60% of the time, where chance would give a third. On another, with 349 models, it was 42% against 13%. Models from one company had more errors in common, and so did the more accurate models (Kim et al., ["Correlated Errors in Large Language Models"](https://arxiv.org/abs/2506.07962), ICML 2025).

In the experiment with planted errors, the best reviewer from another company was not significantly better than a fresh session of the same model. Together they did better: over three runs, one review from each matched 45 to 57% of the errors, and two from the same model 30 to 43%. Two reviews by the outside model came close to the mixed pair (Song, ["When Does a Second Model Help?"](https://arxiv.org/abs/2610.01471), 2026). The price is a second integration and no prompt cache in common ([post 23](hrn-023)).

> **Tip.** Now and then, give the evaluator work that you know to be bad. An evaluator that waves everything through looks just like a generator that has become excellent, and this is a cheap way to tell them apart. Keep those bad examples as a fixed set ([post 22](hrn-022)).

### A verdict the generator can act on

`accepted` steers the loop, and `report` steers the next attempt. "Does not meet the bar" sends the generator off to change something, anything, at full price. A useful report names the criterion, the place and what was observed, like the line for criterion 2 above.

Should it also name the repair? Rajasekaran's evaluator sometimes did, down to the condition that should stand in the code. That gives the generator a good start. It also ties the next verdict to the evaluator's own idea. So let it suggest, let the generator write, and let the check decide.

---

## 7. An evaluator that gathers its own evidence

An evaluator that reads "all tests pass" in the generator's summary is grading a claim. One that runs the tests is grading the work.

Rajasekaran's evaluator used a browser through Playwright MCP (the Model Context Protocol of [post 07](hrn-007)) "to click through the running application the way a user would". It tried the interface, the application programming interface (API) and the state of the database. Each criterion had a threshold, and one miss failed the sprint. The checks in our script work the same way on a small scale: they load the generated `parse.py` and call it.

First-hand evidence also takes some power from the biases of Section 6. A generator can pad its summary. It has a harder time padding a screenshot that the evaluator took itself. The evaluator still has to read the screenshot correctly, and it has its limits: Claude "can't actually hear", so on a music program it was little help in matters of taste.

> **Good to know.** Claude Code's built-in `/goal` command also puts a second model in charge of "done". That model runs nothing itself. It judges by what Claude has shown in the conversation ([documentation](https://code.claude.com/docs/en/goal), checked on 24 December 2026). So have the test output printed there.

### Enforce the boundary at the tool layer

An evaluator that finds a fault may want to repair it. Then the author and the grader are one again. "Never edit the files" in its prompt is a request ([post 13](hrn-013)). Leave the tool out.

In our script each role has a **registry**, the list of tools that it may call ([post 06](hrn-006)). The generator's holds `read_file` and `write_file`, the evaluator's only `read_file`. On attempt 2 the stand-in reaches for the fix, and the call is refused before it runs. (The generator's `write_file` takes any path, test files included. A real one needs a list of allowed paths.)

> **Find the mistake.** "Our evaluator has no write tool," says a colleague. "It has `read_file`, and `bash` to run the tests. So it cannot change the work." What is wrong?

<details>
<summary>Show the mistake</summary>

**A shell can write files too.** `sed -i` or `>` needs no write tool. Anthropic's example evaluator has no Write or Edit tool, but it has Bash for `git diff`, and its own description warns that this is "NOT a hard read-only boundary". Take the shell away, or run the evaluator in a sandbox that holds only a copy. A copy alone is not enough, because a shell can still reach the original.

</details>

There is a second gap, and our script has it. To check the work, it *runs* the generated code in its own process. Code that runs there can change anything there, including the judge. A registry limits what the evaluator's model may call, and it does not limit what the generator's program does while it is being tested. That needs a sandbox ([post 14](hrn-014)).

---

## 8. Nobody is checking the planner

The evaluator compares the work with the contract. What compares the contract with the task?

![A chain of cards from the task through the planner, the contract and the generator to the evaluator. A purple bracket marks the work checked against the contract; a red bracket marks the contract not checked against the task. A person below compares the contract with the task.](diagrams/03-the-unchecked-edge.svg)

*The same roles in a row, with the comparison that is missing and the place for a person.*

Nothing does. If the planner forgets a requirement, the generator meets every criterion, the evaluator accepts, and the result is wrong. And there is now a green verdict that speaks *for* the wrong result.

Our own contract has such a hole: nothing in it says what `parse()` should do with a negative amount, so no attempt is ever tested for one.

Agreeing the contract with a second role helps a little, because somebody else has read the criteria before the work begins. In our script that role looks only for criteria that cannot be judged, and not for criteria that are missing. And two roles on the same model are likely to overlook the same thing.

In Rajasekaran's harness the evaluator did compare each contract with the planner's specification, and nobody compared the specification with the request. The planner was also kept away from technical detail: a mistake in the specification would "cascade into the downstream implementation".

What does help is a person at the right place:

- **A person reads the contract against the task.** It takes minutes, at the moment when a missing line is still cheap to add. This is the approval of [post 15](hrn-015), spent where it does most. It does not replace a look at the result.
- **The criteria quote the task.** A paraphrase has already lost something. A quotation can be compared.
- **A contract that always passes at the first attempt is suspicious.** The generator may be excellent. The criteria may also be too easy.

> **Watch out.** A contract may turn out to be wrong halfway. Then stop, change it in the open, and start the attempts again. If criteria are softened between two attempts, the pass rate rises and the complaints from users stay where they were.

---

## 9. The cost of the extra roles

Count the calls first. `run_sprint` plans once and then pays for a generator and an evaluator on each attempt. Three revisions allow four attempts, so $1 + 4 + 4 = 9$ calls at most, if every role needs a single call. One agent that answers directly makes one.

Our script made eight calls, because the evaluator was also asked to agree the contract. Counted on its toy prompts, three roles cost 4.6 times as much as one call that writes the same final file.

<details>
<summary>Show the script's output</summary>

```text
             calls   input  output   dollars
planner          1      35      72   0.00079
generator        3     554     222   0.00333
evaluator        4     378      53   0.00129
three roles      8     967     347   0.00540
one agent        1      42     109   0.00117
multiple: 4.6 times one agent's dollars (illustrative)
```

By hand: $967 \times 2 + 347 \times 10 = 5{,}404$ millionths of a dollar, against $42 \times 2 + 109 \times 10 = 1{,}174$. The rates are those of Claude Sonnet 5.6, 2 and 10 dollars per million input and output tokens ([pricing page](https://platform.claude.com/docs/en/about-claude/pricing), checked on 25 December 2026). The tokens were counted with `tiktoken`, which is not Claude's own tokeniser, and the model's thinking, billed as output, is left out. The generator costs most, because each attempt reads the contract, the last report and its own file again.

</details>

Real work looks different. Rajasekaran gave one brief, a "2D retro game maker", to a single agent and to the full harness, both on Claude Opus 4.5. Later the simplified harness got another brief, a music program, on Opus 4.6:

| Run | Wall clock | Cost, US dollars |
| --- | --- | --- |
| Single agent, game maker | 20 minutes | 9 |
| Full harness, same brief | 6 hours | 200 |
| Simplified harness, music program | 3 hours 50 minutes | 124.70 |

The full harness cost $200 / 9 \approx 22$ times as much and took $360 / 20 = 18$ times as long. In return, "the difference in output quality was immediately apparent": its game could be played, and in the single agent's version "the actual game was broken".

Before you plan with that 22, look at what was compared. It is one run on each side, and the author judged the results alone. The two runs also did not build the same thing: the planner had been told to be ambitious, and its plan included sound, animation and an assistant that draws sprites. So part of the price is for more program. By our grades in [post 04](hrn-004), this is *reported* evidence.

> **Predict first.** The music program cost $124.70. The evaluator worked through the running program three times, in a browser. What share of the bill was that?
>
> - **A.** About 8%
> - **B.** About 30%
> - **C.** About 50%

<details>
<summary>Check your prediction</summary>

**A.** The three passes cost $3.24, $3.09 and $4.06, together $10.39. The planner cost 46 cents. Building took the remaining $113.85. The second and third building rounds, which followed the evaluator's findings, came to $42.77, about a third of the bill.

</details>

So in this one breakdown, judging was cheap, and acting on the judgement was not. That money went into gaps which a single agent would probably have left open.

Three things push the price up as the work grows ([post 23](hrn-023)). The evaluator reads the whole artefact again on every attempt. The prompt cache helps less than with one agent. And the roles wait for each other, so their times add up.

---

## 10. When a single agent is enough

The contract turns "one agent or three?" into a better question: how much of this list can code settle?

| How much of the contract code can check | What grades it | What it costs | What it fails to catch |
| --- | --- | --- | --- |
| All of it | A type checker and a test suite, in the loop of post 11 | One agent, one call per attempt | Whatever the tests do not ask: a correct program that nobody wanted |
| Most of it | Tests, and an evaluator for the rest | One agent, and a small judged call per attempt | Criteria that nobody wrote down, and the judge's mistakes |
| Little of it, and little is at stake | The generator's own review, as a first pass | A second call in the same context | Much of what the author has already missed |
| Little of it, and a mistake is expensive | All three roles, with an evaluator that uses tools | Many times one agent | A hole in the contract, and the judge's mistakes |

Read the last column from top to bottom. No row is empty. You are not choosing whether something slips through, but which kind of thing.

So ask of each criterion: *can this check be written as code?* If it can, write it. If it cannot, and a mistake would cost more than the extra calls, give it to a separate evaluator with a contract. A design decision, a piece of prose or a refactoring that no single test captures are good candidates.

---

## 11. Make it run

[`three_roles.py`](codebox) runs in the code panel and calls no model. Look for three things in its output: the refused criterion before attempt 1, the attempt that passes every coded check and still fails, and the refused write.

## Case file: the lighthouse keeper's attic

The studio below is invented, and so is its room. The rules come from this post.

You run a studio that builds escape rooms. The next one is called The Lighthouse Keeper's Attic, and it opens in three weeks. A harness with three roles has written the plan of its puzzles. Your brief said: "Sixty minutes, for two to six players. No puzzle may need knowledge from outside the room."

The planner turned that into four criteria. A script checks the first three:

1. The code that the clues give opens each lock.
2. The estimated times add up to 55 minutes at most.
3. Every object in the plan is on the list of props.
4. No puzzle needs knowledge from outside the room. (evaluator)

The evaluator has its own context and runs on the same model as the generator. The first attempt came back as `PASS`. On Friday two friends play a test round and get stuck twice. In puzzle 2 a lamp blinks in Morse code, and nothing in the room explains Morse. In puzzle 4, three levers in three corners have to be held down at once.

> **Case question 1.** Take the levers first. Where did the mistake get in?
>
> - **A.** With the planner: no criterion says that two people must be able to solve every puzzle.
> - **B.** With the evaluator: it should have noticed that three levers need three people.
> - **C.** With the generator: it broke a rule of its contract, and the scripts missed it.

<details>
<summary>Check your answer</summary>

**A.** "For two to six players" stood in the brief and never reached the contract. The generator kept to its contract, and the evaluator graded what it was given. An evaluator might have mentioned the levers anyway, but nothing in the pattern makes it compare the plan with your brief.

</details>

> **Case question 2.** Morse is another matter, because criterion 4 covers it. What is most likely to catch such a puzzle next time?
>
> - **A.** Show the evaluator the generator's reasoning, so that it understands the puzzle better.
> - **B.** Ask the same evaluator three times, and let the majority decide.
> - **C.** Have the plan name, for each puzzle, the prop that supplies the knowledge, and let a script look it up in the list.

<details>
<summary>Check your answer</summary>

**C.** Generator and evaluator know Morse equally well, so to both of them nothing seemed to be missing. That is a shared blind spot, and a separate context does not remove it. Asking three times probably gets you the same opinion three times. Option C turns much of the judgement into something code can check. Whether the prop really explains the code is still for a person to try.

</details>

> **Case question 3.** Your partner now wants three roles for everything, including the booking confirmations, which hold a date, a time and an address in a fixed template. What do you decide?
>
> - **A.** Agree, because one standard for all texts is easier to keep.
> - **B.** One agent and a script for the confirmations, and three roles for the rooms, with a person who reads each contract against the brief.
> - **C.** Drop the evaluator everywhere, since it has just missed a puzzle that nobody could solve.

<details>
<summary>Check your answer</summary>

**B.** A script can settle everything that matters in a confirmation, so a judge would add cost and an opinion that nobody needs. The rooms need judgement, and there a mistake costs an evening with paying guests. Option C throws out a check because it is not perfect. No row of the table in Section 10 is.

</details>

<details>
<summary>Close the case</summary>

You add two criteria: every puzzle states how many people it needs, and a script refuses any number above two; and every puzzle names the prop that supplies its knowledge. The levers are mounted closer together, so that one person can hold two. A page with the Morse alphabet goes into the keeper's logbook.

From now on you read each contract next to the brief before the first attempt, which takes about ten minutes. The new plan passes, and next Friday another pair plays it, two people who have not seen the room. The studio has had its marble all along. It is called a test group.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Grading in the maker's conversation, or in a copy of it.
2. Starting without an agreed "done", or softening it between two attempts.
3. Asking a judge what a test could settle.
4. Taking `PASS` for the truth, although the evaluator may share the generator's blind spots.
5. Giving the evaluator a tool that can write, and forgetting that a shell is one.
6. Letting nobody compare the contract with the task.

---

## Further reading

- Prithvi Rajasekaran, ["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, 24 March 2026): the three roles, sprint contracts, the costs, and what was later removed.
- Anthropic, [`cwc-long-running-agents`](https://github.com/anthropics/cwc-long-running-agents) (GitHub, 2026): an evaluator without edit tools, and the file with its findings.
- Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 26 November 2025): the earlier design with two agents.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): the split among other harness patterns.
- Khullar et al., ["Self-Attribution Bias: When AI Monitors Go Easy on Themselves"](https://arxiv.org/abs/2603.04582) (2026), and Panickssery, Bowman and Feng, ["LLM Evaluators Recognize and Favor Their Own Generations"](https://arxiv.org/abs/2404.13076) (2024): two ways in which a model is kind to itself.
- Song, ["Cross-Context Review"](https://arxiv.org/abs/2603.12123) and ["When Does a Second Model Help?"](https://arxiv.org/abs/2610.01471) (2026, both preprints): what a fresh session or another model can add, and what not.
- Zheng et al., ["Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena"](https://arxiv.org/abs/2306.05685) (NeurIPS 2023), and Kim et al., ["Correlated Errors in Large Language Models"](https://arxiv.org/abs/2506.07962) (ICML 2025): the biases of a judge, and the mistakes that models share.
- [Evaluation](ctx-020) in *Context Engineering*: the same weaknesses of a judge, for single outputs.
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a reading list with a section on planning and task decomposition.

## What to read next

- **[Post 13 - Hooks and deterministic enforcement: guardrails as code](hrn-013):** for rules that should not depend on any model's judgement.
- **[Post 16 - Multi-agent orchestration: topologies, and when not to](hrn-016):** for agents that each have a task of their own.
