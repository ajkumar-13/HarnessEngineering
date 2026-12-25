# 04 - Why the harness beats the model: the evidence

> **TL;DR.** This series rests on a bold claim: for an agent, the machine around the model often matters more than which model you picked. In this post we put the evidence on trial. We sort it into **firm**, **controlled** and **reported**, look for the weak spot in every result, our favourite one included, and find out why models and harnesses are so hard to separate. Then we turn it into a test that you can run on your own agent before you pay for a bigger model.

![A dot plot of five cited results, each one model under a weaker and a stronger harness: Terminal-Bench 2.0, 52.8% to 66.5%, firm; two models on a tau-squared-bench subset, 33% to 53% and 43% to 53%, firm; SWE-bench Lite, 11.0% to 18.0%, controlled; GAIA Level 2, 56% to 84%, controlled, the largest gap in its study. A sixth row, the reported "up to 6x", has no marks: its source names no model, benchmark or base.](diagrams/01-graded-evidence.svg)

*Each row is one model in two harnesses. The words on the right say how far you can trust the row. The last claim is the most impressive, and it has nothing to plot.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **The claim is narrow.** For a given model on a given agentic task, the harness often moves the result more than a plausible change of model. Models still matter.
- **The best-known result is firm, and not as pure as it sounds.** One coding agent gained 13.7 points with the same weights, but perhaps not with the same reasoning setting.
- **Which lever is larger depends on the models you compare.** With three close models, harnesses moved the score by 8.5 to 13 points and models by 2.5 to 5. With a small model in the field, the model was the larger lever.
- **"Six times better" may be six tasks against one.** A multiple without a base is a direction and not a number.
- **Benchmarks move too.** When 28 faulty tasks were repaired, two harnesses with the same model changed places.
- **Test before you upgrade.** Try the missing information, then a fitted harness, and only then the bigger model.
- **A fix is bought, and an upgrade is rented.** You pay for the second one on every run.

**Have ten minutes?** Read [Section 2](#2-the-firm-evidence-one-model-one-benchmark-seven-harness-changes) for the famous result, [Section 5](#5-what-the-evidence-does-not-show) for its limits, and [Section 8](#8-telling-a-harness-problem-from-a-model-problem-in-three-runs) for the test.

</details>

> **Before you start.** All results are cited, and we checked them at their sources in December 2026. The sums on costs are illustrative, and we say so there.
>
> **Prerequisites:** [Post 01 - From context to harness: the third era](hrn-001).
>
> **Safe to skip?** You can skip this post if you can already grade a harness result as firm, controlled or reported, say why a leaderboard rank is weaker evidence than a score, and run a test that separates a harness problem from a model problem.
>
> **After reading, you will be able to:**
>
> - State the claim that the harness beats the model with its scope, and say what it does not claim.
> - Grade a harness performance claim as firm, controlled or reported, and say what each published result does not show.
> - Explain how co-training couples a model to its harness, and why the best harness for a task need not be the one the model was trained in.
> - Run the three-run test that tells a harness problem from a model problem, and read its verdict.
> - Order the moves for an underperforming agent, and show why a harness fix bought once beats a model upgrade paid on every run.

---

## 1. The question: how strong is the evidence?

Two crews of a rowing club race over two kilometres. The Herons row the club's new boat and need 7:02. The Otters row the old one and need 7:12. At the bar, everybody agrees that the Herons are the better crew.

An Otter asks for one more race, with the boats swapped. Now the Otters need 7:04 in the new boat, and the Herons 7:10 in the old one.

> **Predict first.** The gap in the first race was ten seconds. How much of it belongs to the boat?
>
> - **A.** All ten seconds, because the new boat won both races.
> - **B.** About eight seconds.
> - **C.** About two seconds.

<details>
<summary>Check your prediction</summary>

**B.** Follow one crew. The Herons need 7:02 in the new boat and 7:10 in the old one, so the boat is worth eight seconds to them, and the Otters lose the same eight. Now follow one boat: in either of them, the Herons are two seconds faster. The bar was right about the better crew, and wrong about what won the race.

</details>

An agent is a crew in a boat: `Agent = Model + Harness`. When one agent beats another, we usually hear the name of the model. The claim of this series is that **for a given model on a given agentic task, the harness often moves performance more than a plausible model swap would.**

The slogan version is Addy Osmani's "A decent model with a great harness beats a great model with a bad harness" ([Osmani, 2026](https://addyosmani.com/blog/agent-harness-engineering/)). Zhang et al. give it a formal one, the **Binding Constraint Thesis** (["Stop Comparing LLM Agents Without Disclosing the Harness"](https://arxiv.org/abs/2605.23950), 7 May 2026). On long tasks, with large language models (LLMs) of comparable strength, "performance variance is governed more by harness configuration than by model choice". They see the harness as a controller that steers an unpredictable part, the model.

### What the claim does not say

- **Not "models do not matter".** A survey by Guo et al. (14 June 2026) finds that on one leaderboard "Model upgrades lift whole harness families" ([Guo et al., 2026](https://arxiv.org/abs/2606.20683)). It argues that quality comes from model, harness, task and evaluation together.
- **Not "any model with a good harness beats any model".** Once the harness supplies the right tools, context and control, what limits the result is whether the model can use them. We call that limit the **scaffolding ceiling**. No boat makes a rower out of a passenger.

[`harness_knobs.py`](codebox) shows the two sides in code. It sorts the arguments of `run()`, which starts the small harness of [post 24](hrn-024):

```text
run() takes 9 parameters
the model:   model
the task:    task
the harness: registry, system, verify, workspace, max_iters, token_budget, no_progress_window (7)
```

The seven are the tools, the system prompt, the verification gate, the workspace, and exits (2) to (4) of [post 03](hrn-003). Turning them, says the claim, often does more than replacing `model`.

### Three grades

This series grades every claim about performance with one of three words:

- **Firm:** the same model on the same benchmark, before and after a change to the harness. One crew, two boats.
- **Controlled:** a study that compares scaffolds, with the model and the tasks held fixed.
- **Reported:** a claim at second hand, whose model, benchmark or base we cannot check.

A grade says how a result was obtained. It does not say that the result will hold for you.

---

## 2. The firm evidence: one model, one benchmark, seven harness changes

The best-known result comes from LangChain. In ["Improving Deep Agents with harness engineering"](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) (LangChain blog, 17 February 2026), Viv Trivedy reports that the team's coding agent, `deepagents-cli`, went from 52.8% to 66.5% on Terminal-Bench 2.0, a gain of 13.7 points. The team kept the model fixed at `gpt-5.2-codex` and changed only the harness. This is the firm grade.

[Terminal-Bench 2.0](https://www.tbench.ai/news/announcement-2-0) was released on 7 November 2025 by a team at Stanford University and the Laude Institute. It has 89 tasks, checked by hand and with the help of models. Each runs in its own container, and tests check the state that the agent leaves behind ([Merrill et al., 2026](https://arxiv.org/abs/2601.11868)). On 89 tasks, the gain is worth $0.137 \times 89 = 12.2$ tasks: about 47 before and about 59 after. (The conversion is ours.)

The tasks and the weights were the same, so the model could do more than the first harness got out of it. That argument needs the **score**. The article also says that the agent went "from Top 30 to Top 5", and a rank is weaker evidence, because it depends on who else is on the list. The same 13.7 points could be worth two places on a sparse leaderboard and twenty on a crowded one (illustrative numbers).

### One knob that is not like the others

The team tuned the system prompt, the tools and the **middleware**, LangChain's word for hooks around model and tool calls. It also set how much the model reasons before it acts. This model has four settings for that: `low`, `medium`, `high` and `xhigh`. More reasoning takes more time, and every task has a time limit.

> **Predict first.** The team ran the agent with `xhigh` from start to finish, and again with `high`. What happened?
>
> - **A.** `xhigh` won, because the model thought harder about each step.
> - **B.** They came out about the same, because it is the same model.
> - **C.** `xhigh` lost by about ten points.

<details>
<summary>Check your prediction</summary>

**C.** `xhigh` scored 53.9%, "due to agent timeouts", and `high` scored 63.6%. An excellent answer after the bell counts as no answer. The team settled on `xhigh` for planning and checking and `high` for the building in between, and that version reached 66.5%.

</details>

> **Watch out.** So this result may not belong to prompts and middleware alone. Two reasoning settings lay almost ten points apart, and the article does not say which one the 52.8% used. It also saw no large differences between ways of splitting the reasoning.

![One Terminal-Bench run left to right in three phases, plan and discover, build, verify and fix, around the same weights, gpt-5.2-codex. The system prompt spans the run; the reasoning setting reads xhigh, high, xhigh. Local context acts at the start, loop detection on repeated edits, time-budget warnings along the run, and the pre-completion checklist as a gate at the exit.](diagrams/02-changes-around-the-model.svg)

*Two of the seven changes are in the system prompt, four are middleware or injected text, and one is the reasoning setting.*

<details>
<summary>Show the seven changes, and what each one is for</summary>

The article does not number its changes. The count of seven, the components and the failure modes are our reading.

| Change, as the write-up describes it (Trivedy, 2026) | Component | Failure mode it targets |
| --- | --- | --- |
| System-prompt guidance for a build-verify loop: planning and discovery, build, verify, fix | verification | victory declaration |
| `PreCompletionChecklistMiddleware`: "intercepts the agent before it exits and reminds it to run a verification pass against the Task spec" | verification | victory declaration |
| `LocalContextMiddleware`: maps the working directory and its parent and child directories at the start, and runs bash commands to find tools such as Python installations | context management | none of the six: an agent that does not know its environment |
| Prompting for testable code: follow file paths in the task exactly, test edge cases, expect to be measured by programmatic tests | context management | none of the six: work that a grader cannot check |
| Injected time-budget warnings that nudge the agent to finish and to start checking | loop (the budget, made visible to the model) | none of the six: a run that times out |
| `LoopDetectionMiddleware`: counts the edits to each file and suggests another approach after N edits to the same one | hooks | doom loop |
| An "xhigh-high-xhigh" reasoning sandwich: more reasoning for planning and verification than for the build between them | none of the eleven: a model setting that the harness chooses | none of the six |

</details>

Apart from the comparison of reasoning settings, the article does not say how many points each change was worth, and it states no margin of error. So we know *what* they changed and not *which part* did the work.

### A second experiment

In ["Tuning Deep Agents to Work Well with Different Models"](https://www.langchain.com/blog/tuning-deep-agents-different-models) (LangChain blog, 29 April 2026), Trivedy and Mason Daugherty start from "A single harness can't be optimal for every model". They built a **profile** for each model, a set of overrides for prompts, tools and middleware. On a selection of harder τ²-bench tasks, a profile moved GPT-5.3-Codex from 33% to 53% and Claude Opus 4.7 from 43% to 53%, each against the default harness. That is firm too, with one reservation: the team that built the profiles also chose the tasks.

---

## 3. The controlled evidence: hold the model, vary the scaffold

A team that improves its own agent shows that a gain is possible. To learn more, we need studies that set out to compare.

### Three scaffolds, five models

Jason Starace's ["Scaffold Effects on GAIA"](https://arxiv.org/abs/2606.08529) (7 June 2026) registered its predictions before the data came in. It compares three scaffolds: ReAct (one model that reasons and acts in turn), a planner-actor-rater team, and a planner followed by an executor. Five models each try the questions three times. The benchmark is GAIA, a set of questions for general assistants, at Levels 1 and 2. The models are Claude Opus 4.7, Sonnet 4.6 and Haiku 4.5, Gemini 3.1 Pro Preview, and GPT-5.5.

The headline is that "Scaffold choice alone moves measured accuracy by as much as 28 percentage points within a single model". This is the controlled grade. The cell is Claude Opus 4.7 at Level 2, where planner-actor-rater scored 84% and ReAct 56%. Three things belong next to it:

- **It is the largest gap in the study.** GPT-5.5 moved by 6 points at the same level. The team design clearly beat ReAct for the Claude models, and not for Gemini or GPT-5.5.
- **It leaves out attempts that a provider's software bug spoiled.** With those counted as failures, the gap is 14 points.
- **ReAct also had different tools.** The author says that comparisons with it measure the loop and the tools together.

Starace concludes that scores from a single scaffold "are scaffold-conditional estimates and that the elicitation gap is not guaranteed to shrink as models improve". The **elicitation gap** is the distance between what a model can do and what its scaffold gets out of it, the harness gap of [post 01](hrn-001). The study had predicted that stronger models would depend less on the scaffold. On the same count, that held for the Claude models at Level 1, and at Level 2 the strongest of them gained the most. So "wait for the next model" is not a safe plan.

### One interface, before the word existed

SWE-agent (Yang et al., first posted in May 2024; NeurIPS 2024) gave a model a few well-shaped commands for viewing, searching and editing files, with short feedback after each action. The authors call this an agent-computer interface (ACI). Their agent solved 12.47% of the full SWE-bench test set, 286 of 2,294 tasks, against a previous best of 3.8% ([Yang et al., 2024](https://arxiv.org/abs/2405.15793)).

That pair does not show what the interface did. The 3.8% came from another model, Claude 3 Opus, in a system that looked up files and did not interact: new crew, new boat. The fair comparison is on the 300 tasks of SWE-bench Lite: with GPT-4 Turbo held fixed, the ACI resolved 18.0% against 11.0% for an agent with a plain Linux shell. That is controlled, peer-reviewed, and about twenty-one months older than the first articles on harness engineering.

### Both levers in one table

Did you notice what is missing? The claim says that the harness moves the result *more than a change of model*. Starace's own table is a warning. At Level 2, the five models lie 33 to 62 points apart within one scaffold, and the three flagships among them 4 to 21 (our subtraction). Put a small model in the field, and the crew matters more than the boat.

Zhang et al. chose three close models. They ran them in three harnesses on 100 tasks from SWE-bench Verified, twice each. The table shows the average percentage of tasks solved:

| | Minimal harness | Improved | Full | Best minus worst harness |
| --- | --- | --- | --- | --- |
| GLM-5.1 | 52.5 | 56.5 | 65.5 | **13.0** |
| GPT-5.4 | 55.0 | 58.5 | 63.5 | **8.5** |
| Kimi K2.6 | 52.0 | 59.0 | 60.5 | **8.5** |
| Best minus worst model | **3.0** | **2.5** | **5.0** | |

Along a row, the harness moves a model by 8.5 to 13 points. Down a column, the model moves a harness by 2.5 to 5. The authors also give the ratio of the two variances: 7.8.

> **Find the mistake.** A colleague reads this table and writes: "Science has settled it: the harness matters 7.8 times as much as the model." The 7.8 is quoted correctly. What is wrong?

<details>
<summary>Show the mistake</summary>

**The ratio depends on who was invited.** The three models were chosen *because* they stood close together on a leaderboard. The harnesses were built to be far apart, and the first has no retries and no checks. Put two equal crews into a racing boat and a bathtub, and you will find that boats matter enormously. The authors say themselves that they "do not claim that the 7.80× ratio is universal".

And 7.8 compares variances, which are squared points. In plain points, the average gaps are 10 and 3.5, not quite three to one.

</details>

This is controlled evidence for the claim as we worded it: a *plausible* swap, between models of similar strength. It is also one preprint, on 100 tasks, by authors who argue for the thesis.

---

## 4. The softer evidence: reported multiples, treated as reported

Bigger numbers travel faster. MindStudio's ["What Is Harness Engineering?"](https://www.mindstudio.ai/blog/what-is-harness-engineering) (8 May 2026) says that "the same underlying model can produce performance gaps of up to 6x depending on how the agent wrapper" is designed. It credits a study from Stanford and Tsinghua and does not link it. For this figure it names no model, no benchmark and no baseline. Further on it gives "roughly 5% to 30%+" on SWE-bench, also without a source. It is reported.

Six times *what*? A paper led from Stanford, [Meta-Harness](https://arxiv.org/abs/2603.28052) (30 March 2026), opens with a sixfold gap and cites another paper for it, [SWE-Bench Mobile](https://arxiv.org/abs/2602.09540) (10 February 2026). There, Claude Opus 4.5 solved 12% of the tasks in one agent and 2% in another. The benchmark has 50 tasks. So this sixfold gap is six tasks against one.

We cannot say whether that is MindStudio's source. It does show that the smaller the base is, the more impressive the "times" sounds.

Five questions grade any such claim, ours included:

| Ask of the claim | LangChain, +13.7 points | Starace, up to 28 points | The reported 6x |
| --- | --- | --- | --- |
| Is the model named and held fixed? | Yes: `gpt-5.2-codex` | Yes: five models, each held fixed | Not stated |
| Is the benchmark named, with its version? | Yes: Terminal-Bench 2.0 | Yes: GAIA validation, Levels 1 and 2 | Not stated |
| Is the harness described? | The changes are listed | Three named scaffolds | No |
| A controlled comparison, or a snapshot? | Before and after, one team | Controlled, three attempts per question | Unknown |
| A difference in score, or in rank? | Score | Score | A multiple without a base |

A claim that answers the first three is usable. One that answers none of them is a direction and not a number. The direction, to be fair, agrees with everything above.

> **Tip.** The best answer to somebody else's number is your own. [Post 22](hrn-022) shows how to measure a whole harness, and [evaluation](ctx-020) in *Context Engineering* how to measure a single output.

---

## 5. What the evidence does not show

Now our own numbers get the same treatment. They have five limits.

**A rank is not a score.** The LangChain result travelled as "Top 30 to Top 5". Faros AI's [guide](https://www.faros.ai/blog/harness-engineering) (22 May 2026) has the agent move "from the 30th to the 5th place", in March and not in February. If rank and score disagree, follow the score.

**Tuning can overfit.** Seven changes, tried again and again on the same 89 tasks, are seven chances to fit those tasks and no others. The write-up warns of this itself: "Changes that overfit to a task are bad for generalization and can lead to regressions in other Tasks" (Trivedy, 2026). Nothing promises you 13.7 points on your own code. That is why [post 22](hrn-022) keeps some tasks aside that nobody tunes on.

**A gain belongs to its model.** Providers recommend different prompts and different tools for their models. The profiles of Section 2 follow that advice, and they were worth ten to twenty points.

> **Watch out.** You copy a celebrated harness and run it with another model. The score hardly moves, and you conclude that harness work does not pay. What you tested was a boat built for somebody else's crew.

**The effect is not universal.** Starace cites a large controlled study on *safety* benchmarks, in which scaffold effects were small once the format of the evaluation was held constant. Where a harness has little to decide, it has little to add.

**Benchmarks move under the results.** On 6 May 2026, [Terminal-Bench 2.1](https://www.tbench.ai/news/terminal-bench-2-1) was released "to fix issues in 28 of the 89 tasks in Terminal-Bench 2.0". Outside dependencies had changed, some tasks had too little time or memory, and some instructions did not match their tests.

> **Predict first.** On version 2.0, Claude Opus 4.6 scored 58.0% in Claude Code, its maker's own harness, and 62.9% in Terminus 2, the benchmark team's own harness. What happened to the two on version 2.1?
>
> - **A.** They changed places: Claude Code came out ahead.
> - **B.** Both rose by about the same, so Terminus 2 stayed ahead.
> - **C.** Claude Code caught up, and the two were level.

<details>
<summary>Check your prediction</summary>

**A.** In Claude Code, the model scored 70.1%, and in Terminus 2 it scored 63.8%. The model was the same, and 61 of the 89 tasks were not touched. (The notes do not say whether the harness versions were the same.) A verdict on two harnesses turned round when the ruler was repaired. Repairing 28 tasks does not have to help every harness equally: one that needs more time or memory, for example, would gain more from higher limits.

</details>

So a score on 2.0 and a score on 2.1 are two different measurements, and our headline result belongs to the older one. By December 2026 the site shows version 4.1.

The most sober conclusion is that of Zhang et al.: "Until harness specifications are disclosed, leaderboard comparisons for long-horizon agents should be treated as incomplete and potentially misleading."

---

## 6. The "skill issue" reframe: failures are configuration, not weights

Another kind of evidence comes from people who read their own failed runs. HumanLayer's ["Skill Issue: Harness Engineering for Coding Agents"](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents) (12 March 2026) puts it bluntly: "over the course of dozens of projects and hundreds of agent sessions, we kept arriving at the same conclusion: it's not a model problem. It's a configuration problem."

Osmani passes this on as the **"skill issue" reframe**: most agent failures come down to configuration and not to model weights. It is one team's experience, and nobody has published the count behind "most". So it is an opinion and earns none of the three grades. It tells you where to look first.

[Post 05](hrn-005) makes it concrete with six failure modes, each tied to a part of the harness that you can change. For example, an agent that announces victory too early needs a check on its exit, whatever model it runs.

Now and then a new model does remove a failure. In ["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic Engineering, 24 March 2026), Prithvi Rajasekaran describes **context anxiety**: a model hurries to finish as it nears what it believes to be the end of its window. Claude Sonnet 4.5 did this, and "Opus 4.5 largely removed that behavior on its own". Osmani gives the credit to the next version, Opus 4.6. Either way, the harness fix comes first, because it works with the model that you have today.

---

## 7. Why it holds: models are trained inside harnesses

Will the harness matter less as models get better? Perhaps not, because the two grow up together. Trivedy describes the loop in ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain blog, 10 March 2026): "Today's agent products like Claude Code and Codex are post-trained with models and harnesses in the loop." And further: "Useful primitives are discovered, added to the harness, and then used when training the next generation of models. As this cycle repeats, models become more capable within the harness they were trained in."

![A cycle of four steps: a useful primitive is discovered in a harness, added to the harness, used to train the next model, and the model becomes more capable inside that harness. Beside it, two cards. Measured by Ding et al.: skills added 8.1 points on FeatureBench; with the skills trained in and the scaffold removed, the passed rate was 27.7%, and 3.3 of the 8.1 points remained. The side effect, overfitting: change the logic of a tool the model was trained on, and it does worse.](diagrams/03-co-training-loop.svg)

*The loop that makes a model good in its own harness also makes it awkward in others.*

**Can a harness pattern really move into the weights?** Ding et al. tried it on purpose (["Scaffold-Mediated Post-Training"](https://arxiv.org/abs/2608.05156), 2026). First, skills found automatically raised a model's passed rate on the benchmark FeatureBench by 8.1 points. (The passed rate is the average share of tests passed per task.) Then they trained the skills into the weights and took the scaffold away. The rate was still 27.7% "without any external scaffold", and the paper calls this a retention of 85.2%.

> **Watch out.** 85.2% does not mean that most of the *gain* was kept. The model already reached 24.4% before it had any skills, so 3.3 of the 8.1 points were left once the scaffold was gone. Plain fine-tuning on the same data gained 1.1. So some of the pattern did move into the weights, in one preprint.

**The side effect is overfitting.** Trivedy's example is `apply_patch`, the editing tool that Codex models were trained with. Change its logic, and the model does worse: training with a harness in the loop "creates this overfitting". You row best in the boat you learned in.

"But this doesn't mean that the best harness for your task is the one a model was post-trained with," the article goes on. On Terminal-Bench 2.0, "Opus 4.6 in Claude Code scores far below Opus 4.6 in other harnesses".

That was in March 2026, and Section 5 showed how it turned round. On version 2.1, six of the seven models tested in both did better in their maker's harness than in Terminus 2. Only Gemini 3.1 Pro did not. So the home boat is often the faster one, and not always.

Two things follow for you:

- **Look for fit, not for the brand.** The software development kit (SDK) of the model's own provider carries the habits that the model was trained with. It is a good first thing to measure against, and not a guaranteed best.
- **Harness patterns have a shelf life.** What you add today may be built into a later model. Trivedy says of the loop detection: "As models improve, these guardrails will likely be unnecessary, but today helps agents execute correctly and autonomously".

---

## 8. Telling a harness problem from a model problem, in three runs

Your agent has failed a task. Is it the crew or the boat? Take the trace of the failed run ([post 21](hrn-021)) and run the task three more times, changing one thing each time:

| Run | What stays the same | If it passes | What to do next |
| --- | --- | --- | --- |
| **A.** Put the missing information at the top of the window by hand | Model, harness, task | The information was not there, or was badly placed | Repair retrieval, ordering or compaction ([post 09](hrn-009); [why context engineering](ctx-001) in *Context Engineering*) |
| **B.** Use a harness fitted to the model: its provider's own, or a profile | Model, task | The harness did not fit | Copy the pattern that helped ([post 20](hrn-020)) |
| **C.** Use the next model up | Harness, task | A real model gap, *if A and B failed* | Upgrade, then measure again ([post 22](hrn-022)) |

Read them in this order. Only if A and B fail and C passes do you have a model problem: the right information was in view, the harness fitted, and your model still could not do it.

> **Watch out.** Run C is the easiest of the three, so it tends to be the only one. The bigger model passes, somebody notes "model problem", and you pay a higher price from then on. Perhaps one stop condition would have done it, and nobody tried.

### One task is not enough

One task can pass by luck. To compare two harnesses, run both on the same fixed set of tasks, with the same model inside, and count. [`harness_ab.py`](codebox) does that:

```python
def harness_ab(tasks, run_a, run_b):
    """Paired A/B of two harness configs. run_x(task) -> True if resolved."""
    wins_a = wins_b = ties = 0
    resolved_a = resolved_b = 0
    for task in tasks:                      # fixed, versioned set
        a, b = run_a(task), run_b(task)     # same model inside both
        resolved_a += a
        resolved_b += b
        if a and not b:   wins_a += 1
        elif b and not a: wins_b += 1
        else:             ties += 1
    n = len(tasks)
    return {"resolved_a": resolved_a / n, "resolved_b": resolved_b / n,
            "delta": (resolved_b - resolved_a) / n,
            "wins_a": wins_a, "wins_b": wins_b, "ties": ties}
```

> **Predict first.** On 100 illustrative tasks, harness A solves 50 and harness B solves 52. For how many tasks did the change make a difference?
>
> - **A.** Two.
> - **B.** At most four.
> - **C.** These two totals cannot tell you.

<details>
<summary>Check your prediction</summary>

**C.** Two more in total can mean two repaired and none broken, or thirty repaired and twenty-eight broken. In our example it is five and three. That is why the function counts `wins_a` and `wins_b` separately.

</details>

```text
resolved: A 50%, B 52%, delta +2%
paired:   B fixed 5, B broke 3, unchanged 92
```

The average says "a little better". The pairs say that eight tasks changed, three of them for the worse. Ship on that average, and the next run may well put B two points behind.

> **Tip.** A real comparison repeats each task and tests whether the split could be chance. [Post 22](hrn-022) builds one. On its 60 illustrative tasks with one run each, a gain of 6.7 points from 12 changed tasks looks like a coin flip.

---

## 9. How to choose a model once the claim is accepted

You will still choose a model. The claim only tells you *when*. If your agent disappoints:

1. **Diagnose first ([post 05](hrn-005)).** Give the failure a name. If it is one of the six, try its harness fix before any bigger model.
2. **Make the cheap harness fixes.** A verification gate, a stop condition or a hook is often a matter of hours. LangChain's changes were of this kind.
3. **Fit the harness to the model.** Begin with its provider's prompting guide, tool conventions and SDK, and then tune for your task.
4. **Upgrade the model when the three runs say so.** Then a stronger model is exactly right.
5. **Measure again after every change ([post 22](hrn-022)).** Each number in this post is a measurement and not a law.

### Bought once, or rented

Why does the upgrade come so late? A harness fix costs some engineering hours, once. A dearer model costs more on every token of every run, for as long as the system lives.

Let's put sizes on that, all of them illustrative. In the running example of [post 23](hrn-023), a run takes twelve iterations, starts with 6,000 tokens and adds 3,100 on each turn, and every turn reads the whole history again. Call today's price of such a run $C$. The upgrade triples the price per token, so a run costs $3C$, an extra $2C$ on every run. The fix is a missing stop condition. It takes one engineer a day, and we take that day to be worth 1,000 runs at today's price. [`upgrade_cost.py`](codebox) prints:

```text
one run reads 276,600 input tokens; a context that never grew would read 72,000
growth multiplies the input by 3.84
upgrade: 3C a run, 2C extra on every run
fix: 1,000C once; break-even after 500 runs, 2.5 days at 200 runs a day
```

![A line chart of extra spend, in units of one run's price today, against runs, illustrative. The harness fix is a flat dashed line at 1,000; the model upgrade a dashed line rising by 2 a run to 2,000 at 1,000 runs. They cross at 500 runs, two and a half days at 200 runs a day.](diagrams/04-buy-once-rent-forever.svg)

*One side is a constant and the other is a rate. Your own numbers will move the crossing point.*

After $1{,}000 / 2 = 500$ runs, the upgrade has cost as much as the fix, and it goes on costing. The sum is simplified. A fix needs upkeep, a longer prompt is read on every call, and a better model may need fewer turns. So put in your own numbers.

This does not make upgrades a bad buy. The upgrade will still be for sale next week, and by then you will know whether you need it.

## Case file: fourteen wrong rails

The firm below is invented, and so are its numbers. The rules come from this post.

You run the technical office of a firm that builds stairlifts for curved stairs. No two are alike, so the workshop bends every rail to measure. An agent reads the fitter's survey and writes the rail order, and a technician signs it. A wrong rail is five metres of steel that fits no other staircase in the world.

You test the agent on 40 finished jobs whose correct orders you know. It gets 26 right. A colleague has already tried the next model up on the 14 failures. It gets 9 of them right, at three times the price. "So it is the model," says the colleague, and puts the contract on your desk.

> **Case question 1.** What do you want to see before you sign?
>
> - **A.** The larger model on all 40 jobs, so that you know its real score.
> - **B.** Your present model on the 14, first with missing facts added by hand, then in a fitted harness.
> - **C.** The larger model on the 14 again, three times over, to rule out luck.

<details>
<summary>Check your answer</summary>

**B.** Your colleague ran C and skipped A and B. The nine successes show that a larger model can manage without the repair. They do not show that yours needs replacing. Answers A and C would tell you more about the larger model, and that was not the open question.

</details>

You run both. Page two of the survey, with the measurements of the landing, never reached the window. With that page put in by hand, 7 of the 14 orders come out right, and the fitted harness solves 4 more. So you change your harness: both pages go in, with the prompts that the model's provider recommends. On all 40 jobs, 35 orders are now right. The pairs say: 11 fixed, 2 broken, 27 unchanged.

> **Case question 2.** What do you do first?
>
> - **A.** Read the two orders that used to be right.
> - **B.** Release the new harness, because 35 is clearly more than 26.
> - **C.** Go back to the old harness, because a repair must not break anything.

<details>
<summary>Check your answer</summary>

**A.** The total hides them, and they may have something in common. They do: both staircases end at a door, where the rail has to fold away. The new prompt says that a rail is never interrupted. Every such staircase could have gone wrong from now on. Going back would swap these two known errors for eleven others.

</details>

You correct the sentence and run the 40 jobs again: 37 are right. Your colleague suggests letting the agent order steel from Monday, without the technician's signature.

> **Case question 3.** What should you find out before you even discuss that?
>
> - **A.** Whether the larger model would have reached 40.
> - **B.** How much each of your changes contributed.
> - **C.** How the agent does on jobs that played no part in the repair.

<details>
<summary>Check your answer</summary>

**C.** You have read these 40 jobs, repaired what they showed you, and tested on them again. The 37 says how well the harness fits these staircases. Answers A and B are interesting, and neither tells you about the next customer's stairs.

</details>

<details>
<summary>Close the case</summary>

You take 40 other finished jobs, which nobody has looked at. The old harness gets 25 right, and the new one 34. That is less than 37, as you should expect after tuning on the first set, and still a clear gain with the same model.

The contract goes back unsigned. Three jobs of the first set resisted runs A and B, and the larger model had solved one of them. You note that job as a possible model problem and wait for more like it. With 6 wrong orders in 40, the technician goes on signing every one.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Stretching the claim to "models do not matter", or to a harness that rescues any model.
2. Quoting the rank, or a "six times" without a base, when a score is there to be quoted.
3. Forgetting what else changed, such as the reasoning setting, the tools or the version of the benchmark.
4. Copying a harness that was tuned for another model, or taking the provider's own for the best one untested.
5. Trying the bigger model first, and stopping there.
6. Reading the average of a comparison and not the tasks that it broke.

---

## Further reading

- Viv Trivedy, ["Improving Deep Agents with harness engineering"](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) (LangChain blog, 17 February 2026): the firm result and the changes behind it.
- Viv Trivedy and Mason Daugherty, ["Tuning Deep Agents to Work Well with Different Models"](https://www.langchain.com/blog/tuning-deep-agents-different-models) (LangChain blog, 29 April 2026): a profile for each model.
- Viv Trivedy, ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain blog, 10 March 2026): the training loop and its overfitting.
- Y. Zhang et al., ["Stop Comparing LLM Agents Without Disclosing the Harness"](https://arxiv.org/abs/2605.23950) (arXiv, 7 May 2026): the Binding Constraint Thesis, and the table of Section 3.
- J. Starace, ["Scaffold Effects on GAIA: A Controlled Comparison"](https://arxiv.org/abs/2606.08529) (arXiv, 7 June 2026): up to 28 points within one model.
- J. Yang, C. E. Jimenez, et al., ["SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering"](https://arxiv.org/abs/2405.15793) (NeurIPS 2024): the comparison of interfaces.
- J. Guo et al., ["From Question Answering to Task Completion: A Survey on Agent System and Harness Design"](https://arxiv.org/abs/2606.20683) (arXiv, 14 June 2026): where the bottleneck lies.
- F. Ding et al., ["Scaffold-Mediated Post-Training: Co-Evolving Model Parameters and Procedural Scaffold Graphs"](https://arxiv.org/abs/2608.05156) (arXiv, 2026): skills trained into the weights.
- HumanLayer, ["Skill Issue: Harness Engineering for Coding Agents"](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents) (12 March 2026), and Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): the "skill issue" reframe.
- MindStudio, ["What Is Harness Engineering?"](https://www.mindstudio.ai/blog/what-is-harness-engineering) (8 May 2026), and M. Tian et al., ["SWE-Bench Mobile"](https://arxiv.org/abs/2602.09540) (arXiv, 10 February 2026): the reported "up to 6x", and a sixfold gap that you can check.
- [Terminal-Bench 2.0](https://www.tbench.ai/news/announcement-2-0) (7 November 2025) and [Terminal-Bench 2.1](https://www.tbench.ai/news/terminal-bench-2-1) (6 May 2026): the benchmark and its repair. M. A. Merrill et al., ["Terminal-Bench"](https://arxiv.org/abs/2601.11868) (arXiv, 2026), describes how its tasks are built and checked. The [current version](https://www.tbench.ai/) has its own site.

## What to read next

- **[Post 05 - Agent failure modes: victory declaration, context anxiety, doom loops](hrn-005):** the six failures behind the "skill issue" reframe, each with the component that fixes it.
- **[Post 22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B](hrn-022):** how to measure the claim on your own system instead of trusting anybody's figure, ours included.
