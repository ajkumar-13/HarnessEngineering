# 01 - From context to harness: the third era

> **TL;DR.** A language model can be given a perfect request and all the right facts, and still make a mess when it works alone. What was missing is the machine around the model, called the **harness**: everything that turns the model's words into finished work. In this post we find out why the work of building with language models has changed its name for the second time, what belongs to a harness, and where it ends. We also look at how much it matters, and at which of the popular numbers about it you can trust.

![A timeline from 2022 to 2026 with three eras under the axis: prompt engineering in 2022 to 2023, bottleneck phrasing, unit of work a message; context engineering in 2024 to 2025, information, a window; harness engineering in 2026, autonomy and control, a whole run. Above it, flags for December 2024, June 2025 and 10 March 2026.](diagrams/01-three-eras.svg)

*The bottleneck is what held the work back in each era. The window is everything the model reads on one call, and a run is a whole job of many calls.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **The name changed because the work grew.** First we worded a message, then we filled a window, and now we build the machine that runs a whole job.
- **`Agent = Model + Harness`.** The model supplies the reasoning. The harness runs the tools, checks the work, sets the limits and decides when to stop.
- **Context engineering did not go away.** It decides what the model sees on one call, and it is one part of the harness's work.
- **Name the layer before you repair it.** A missing document, a missing stop condition and two agents in each other's way need three different repairs.
- **The harness can be a large lever.** One coding agent went from 52.8% to 66.5% on the same benchmark with the same model.
- **A stuck run is expensive.** In our example, noticing that nothing changes costs 34,000 tokens, and waiting for the limit of 12 turns costs 132,000.
- **Not everything is harness.** The choice of model is outside it, and coordinating several agents is the layer above.

**Have ten minutes?** Read [Section 2](#2-if-youre-not-the-model-youre-the-harness) for the idea, [Section 4](#4-the-vocabulary-pinned-down) for the words and the three questions to ask when an agent fails, and [Section 6](#6-what-a-harness-gap-costs-in-tokens) for the bill.

</details>

> **Before you start.** This is the first post of the series, and it assumes no knowledge of agents. You will meet some Python, and you can follow the argument without it.
>
> **Prerequisites:** none.
>
> **Safe to skip?** You can skip this post if you can already state `Agent = Model + Harness`, tell a scaffold from a harness and a harness from an orchestrator, and say why context engineering sits inside the harness and not beside it.
>
> **After reading, you will be able to:**
>
> - State `Agent = Model + Harness`, and place prompt, context and harness engineering on one timeline with the bottleneck of each era.
> - Explain why context engineering is one component inside the harness, using the seam between one model call and the loop that makes it.
> - Use model, scaffold, harness and orchestration precisely, and assign a product, a component or a failure to the right one.
> - Explain why the same model can succeed or fail on one task depending on its harness, in results and in tokens.
> - Say where the harness ends: what belongs to the model, what belongs to orchestration, and where the sources disagree.

---

## 1. The question: why did the name change again?

You run the front desk of a small veterinary practice, and an artificial intelligence (AI) model helps you to write vaccination reminders. In the first month they sound like letters from a tax office, so you reword your request until they are friendly. In the second month the model congratulates a tortoise on its shiny coat. You now give it each patient's record along with the request, and the letters are right.

In the third month you let it work through the list alone, overnight. In the morning, one reminder has gone out. It was friendly, it was correct, and Biscuit's owner received it 212 times.

The mail program had answered "timed out" each time, although the message had left. So the model did the sensible thing and tried again.

> **Predict first.** You want to be sure that this does not happen tonight. What do you change?
>
> - **A.** The request: add "send each reminder only once".
> - **B.** The program around the model: it counts the attempts, and after two it stops and tells you.
> - **C.** The information: give the model more of Biscuit's record.

<details>
<summary>Check your prediction</summary>

**B.** The wording was fine, and so were the facts. A may help, but it is a request to a model that honestly believed that nothing had been sent. A rule in the program holds whatever the model believes. Biscuit's owner may still get two copies, but not 212. What was missing here was somebody who counts.

</details>

Your three months are a short history of the field. Faros AI's [guide to harness engineering](https://www.faros.ai/blog/harness-engineering) (22 May 2026) divides it into three eras, each with its own bottleneck:

- **Prompt engineering, 2022 to 2023.** The bottleneck was phrasing. You typed one message to a large language model (LLM) and reworded it until the answer improved.
- **Context engineering, 2024 to 2025.** The bottleneck was information. Most of what the model read was no longer your sentence but documents, tool descriptions, memory and history. All that it reads on one call is its **window**, and the work was to fill it well.
- **Harness engineering, 2026.** The bottleneck is autonomy and control. Models no longer answer once. They *run*: dozens of turns, with files edited and tools used, for minutes or hours and with nobody watching each step.

The second name spread after a [post on X by Andrej Karpathy in June 2025](https://x.com/karpathy/status/1937902205765607626) and Anthropic's ["Effective context engineering for AI agents"](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) in September. The sibling series *Context Engineering* tells that story in [why context engineering](ctx-001).

No era threw away the one before. Wording still matters, and it is now a few lines in a longer text. Filling the window still matters, and it is now one job of a running machine. What grew is the *unit of work*: a message, then a window, then a whole run.

---

## 2. If you're not the model, you're the harness

So what exactly was missing at the front desk? Viv Trivedy gave it a very short definition in ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain blog, 10 March 2026): `Agent = Model + Harness`, and "If you're not the model, you're the harness." In the same article, a harness is "every piece of code, configuration, and execution logic that isn't the model itself".

The **model** supplies the reasoning. On its own it can only answer: it can write "send the reminder to Biscuit's owner", and nothing is sent. The **harness** turns such words into action. It runs the **tools**, meaning the functions that the model may ask for, such as "send a message" or "read a file". It keeps records on disk, checks results, limits what the model may touch, and asks the model for the next step until the job is done.

This series sorts all of that into eleven components, and [post 02](hrn-002) gives you the tour. For now, four groups are enough. The *loop* stands in the centre, four components feed the model, four govern it, and two work at a scale larger than one run.

Addy Osmani made the equation widely known in ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026), and adds a bold claim: "A decent model with a great harness beats a great model with a bad harness." Section 5 looks at the evidence. Models still matter. The question is where the next hour of your work pays off, and for agents this series argues that it is usually in the harness.

<details>
<summary>Who said what, and when</summary>

The vocabulary is so young that we can trace it to single articles. All of them appeared within about eighteen months.

| When | Who | What they contributed |
|---|---|---|
| 19 December 2024 | Anthropic Engineering, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) | Agents as "LLMs using tools based on environmental feedback in a loop", the difference between a workflow and an agent, and stopping conditions "such as a maximum number of iterations". |
| June 2025 | Andrej Karpathy, [on X](https://x.com/karpathy/status/1937902205765607626) | Popularised "context engineering", the era before this one. |
| 11 February 2026 | Ryan Lopopolo, OpenAI, ["Harness engineering: leveraging Codex in an agent-first world"](https://openai.com/index/harness-engineering/) | The term used by a model provider, with a production case study behind it. |
| 17 February 2026 | Viv Trivedy, LangChain, ["Improving Deep Agents with harness engineering"](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) | The result of Section 5, with the model held fixed. |
| 10 March 2026 | Viv Trivedy, LangChain, ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) | `Agent = Model + Harness`, and a list of components derived from the behaviour that an agent needs. |
| 19 April 2026 | Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) | Popularised the equation, credited Trivedy with it, and described the ratchet: every mistake becomes a rule. |
| 22 May 2026 | Faros AI, [guide to harness engineering](https://www.faros.ai/blog/harness-engineering) | The three eras, with dates and a bottleneck for each. |
| 25 May 2026 | Hugging Face, ["Harness, Scaffold, and the AI Agent Terms Worth Getting Right"](https://huggingface.co/blog/agent-glossary) | The vocabulary of Section 4: model, scaffold, harness, orchestration. |

Osmani credits Trivedy with coining the term "harness engineering". Mitchell Hashimoto had [used it on 5 February 2026](https://mitchellh.com/writing/my-ai-adoption-journey), six days before OpenAI.

Model providers think in the same terms. The documentation of Anthropic's [Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview), a software development kit (consulted in December 2026), says that it gives you "the same tools, agent loop, and context management that power Claude Code".

</details>

---

## 3. Context engineering is a component inside the harness

Is this only context engineering with a new label? No, and the difference is easy to state:

- **Context engineering** designs what the model sees on *one call*.
- **Harness engineering** designs the machine that decides *which calls to make*, in what order, with what tools, and when to stop.

Filling the window is one of that machine's jobs, and a large one. This series calls it context management. LangChain's [write-up of 17 February](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) says it in one line: "Part of harness engineering is building a good delivery mechanism for context engineering".

You can see the seam in code. [`harness_loop.py`](codebox) uses a scripted stand-in for the model that answers in the shape of a provider's application programming interface (API), so it needs no key and no network. Here is the unit of work of context engineering, one request and one answer:

```python
def one_call(model, task, memory=(), retrieved=()):
    # The whole job is this object: which layers, in which order, at what cost.
    request = {
        "system": SYSTEM,          # scaffold: the system prompt
        "tools": TOOLS,            # scaffold: what the model may reach for
        "messages": [*memory, *retrieved, {"role": "user", "content": task}],
    }
    return model.create(**request)
```

And here is the unit of work of harness engineering. The same call now sits inside a loop. If you do not read Python, look only at the four numbered comments. Each marks an **exit**, a reason to stop:

```python
def run_loop(model, task, max_iters=12, token_budget=None, window=None):
    messages = [{"role": "user", "content": task}]
    read = written = 0
    recent = []
    for turn in range(1, max_iters + 1):                     # exit (2): the iteration cap
        resp = model.create(system=SYSTEM, tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": resp["content"]})
        read += resp["usage"]["input"]
        written += resp["usage"]["output"]
        if resp["stop_reason"] == "end_turn":                # exit (1): a final answer
            return {"exit": "completed", "turn": turn, "read": read, "written": written}
        if token_budget and read + written >= token_budget:  # exit (3): the budget
            return {"exit": "budget", "turn": turn, "read": read, "written": written}
        recent = (recent + [resp["tool_calls"]])[-(window or 1):]
        if window and len(recent) == window and recent.count(recent[0]) == window:
            return {"exit": "no_progress", "turn": turn, "read": read, "written": written}  # (4)
        messages.append({"role": "user", "content": run_tools(resp["tool_calls"])})
    return {"exit": "max_iters", "turn": max_iters, "read": read, "written": written}
```

> **Predict first.** Of the four exits, how many wait for the model to decide that it is finished?
>
> - **A.** One.
> - **B.** Two.
> - **C.** All four.

<details>
<summary>Check your prediction</summary>

**A.** Only exit (1), the final answer, needs the model to say that it is finished. The cap counts turns, the budget counts tokens, and the no-progress exit compares the last few tool calls. These three fire whether the model agrees or not, and the model does not even see them. That is the seam: they are in no window, so filling the window better would not add them.

</details>

Everything in the second block apart from the `create` call is harness: the exits, the tools, and the history (simplified here: a real one keeps each call's id). Our stand-in reads a file, runs the tests, and then asks for the same failing edit on every turn, a **doom loop**. The script prints:

```text
one call: one request, one answer: 'Done.'
loop, model answers on turn 4: completed on turn 4, 24,800 tokens
loop, doom loop, cap only: max_iters on turn 12, 132,000 tokens
loop, doom loop, no-progress window of 3: no_progress on turn 5, 34,000 tokens
```

A **token** is a piece of a word, the unit in which models read, write and are billed. The same stuck model costs 132,000 of them when only the cap can stop it, and 34,000 when the loop notices three identical tool calls in a row (its `window` counts turns, not tokens). Section 6 explains the gap, and [post 03](hrn-003) builds the loop properly, as a file of fewer than a hundred lines with twelve tests.

### One event, two decisions

Long runs fill the window, and then something has to go. *What* do we keep, meaning which facts survive a summary? That is a question of context engineering ([compress strategies](ctx-012) in *Context Engineering*). *When* does the running loop pause, summarise, store the full history on disk and carry on? That is a question for the harness ([post 09](hrn-009)).

Most subjects that the two series share divide in the same way:

| Topic | Context engineering asks | Harness engineering asks |
|---|---|---|
| Model Context Protocol (MCP), a standard for connecting tools | What does a tool's description cost in the window? ([tools and MCP](ctx-015) in *Context Engineering*) | How does the runtime find the tool and call it? ([post 07](hrn-007)) |
| Memory | Which kind of memory is this? ([memory systems](ctx-016) in *Context Engineering*) | What carries it from one session to the next? ([post 10](hrn-010)) |
| Sub-agents | Does a separate window help? ([isolate strategies](ctx-013) in *Context Engineering*) | How are they arranged, and who merges the work? ([posts 16](hrn-016) and [17](hrn-017)) |
| Evaluation | Was this output good? ([evaluation](ctx-020) in *Context Engineering*) | Was the whole run good, and did the change to the harness help? ([post 22](hrn-022)) |
| Hooks, code that runs at fixed points | A preview ([the modern agentic workflow](ctx-026) in *Context Engineering*) | How do we enforce a rule in code? ([post 13](hrn-013)) |

> **Good to know.** If you want the details at the level of tokens, *Context Engineering* covers [attention over a long window](ctx-003), [prompt caching](ctx-005), and the reranking of search results in [select strategies](ctx-009) and [RAG in depth](ctx-011).

---

## 4. The vocabulary, pinned down

People use these words loosely. We use them as the [Hugging Face glossary](https://huggingface.co/blog/agent-glossary) and Anthropic's ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) do. Four of them are layers, and each wraps the one before:

- **Model.** The neural network. On its own it only responds: text in, text out.
- **Scaffold.** What the model works from: the system prompt (its standing instructions), the tool descriptions, how its output is read, and what it remembers from step to step. The scaffold shapes *what the model sees*.
- **Harness.** The runtime that drives the model: it calls the model, runs the tools, decides when to stop, catches errors and enforces limits. "Claude Code, Cursor, Codex, Aider, Cline: these are all harnesses" (Osmani, 2026).
- **Orchestration.** The layer that coordinates several agents as units. A harness drives one model through its loop; an orchestrator manages many agents.

![Four concentric rings: model at the centre, then scaffold, harness and orchestration. A table beside them gives what each ring holds and who engineers it: the scaffold belongs to context engineering, the harness to harness engineering, orchestration to Part IV of this series.](diagrams/02-nested-rings.svg)

*Context engineering works on the scaffold ring, and harness engineering on the runtime around it.*

> **Watch out.** "Harness" has a wide and a narrow meaning. In `Agent = Model + Harness` it is everything that is not the model, so the scaffold is included. Beside the word "scaffold" it means only the runtime. When we look for a fault below, the scaffold is the content that the model sees, and the harness is the code that puts it there and drives the run.

### Do you need an agent at all?

An **agent** is a model with a scaffold and a harness around it that chooses its own path. In a **workflow** the path is fixed in advance by code, and the model fills in the blanks along the way.

> **Predict first.** Back at the front desk, the job is this: each evening, take the patients whose vaccination is due, write one friendly message for each, and send it. What should you build?
>
> - **A.** An agent with a good harness, because the job runs without a person.
> - **B.** A small program that goes through the list and calls the model once for each patient.
> - **C.** One agent for each patient, and an orchestrator above them.

<details>
<summary>Check your prediction</summary>

**B.** Every step is known before the evening begins, so ordinary code can take them in order, and the model only writes. That is a workflow. The code tries each patient once, notes that it did, and moves on, so nobody gets to try 212 times. The 212 messages came from letting a model decide something that had already been decided.

</details>

Anthropic sets the "predictability and consistency" of workflows "for well-defined tasks" against the "flexibility and model-driven decision-making" of agents. So use an agent when you cannot list the steps in advance. When you can, a workflow is usually cheaper, faster and more predictable, and it needs very little harness. An agent needs far more, because something has to limit it, check it and stop it.

### Name the layer, and you have named the repair

"My agent is flaky" is not a diagnosis. Most complaints belong to one layer, and [post 05](hrn-005) describes the failure modes behind them.

| What you hear | Failure mode | Layer | What to change |
|---|---|---|---|
| "It says it is done, but it isn't." | victory declaration | harness | verification ([post 11](hrn-011)) |
| "It wraps up early when the session runs long." | context anxiety | harness | context management ([post 09](hrn-009)) |
| "It makes the same edit over and over." | doom loop | harness | the loop's no-progress exit ([post 03](hrn-003)) |
| "It ignores our conventions every time." | silent drift | harness | memory and hooks ([post 10](hrn-010)) |
| "It ran a destructive command." | destructive action | harness | hooks and permissions ([posts 13](hrn-013) and [14](hrn-014)) |
| "It retrieved the wrong file." | none | scaffold | what goes into the window ([select strategies](ctx-009) in *Context Engineering*) |
| "My two agents overwrote each other." | none | orchestration | rules for a shared repository ([post 17](hrn-017)) |

> **Watch out.** The tempting repair for a doom loop is a sentence in the system prompt: "stop when the work is done". That edits the scaffold, while the fault is in the harness. If nothing in the loop checks whether anything has changed, the same edit can come back on the next turn.

**And when is it really the model?** Ask three questions, in this order:

1. **Is it the scaffold?** If the information is not in the window, or is buried where the model pays little attention to it, repair that first.
2. **Is it the harness?** The information is there and each step looks sensible, yet the run stops too early, repeats itself, or declares victory unchecked. You can repair this today, without waiting for a new model.
3. **Is it the model?** Only when the right information is in a sensible place, the loop has checked the work, and the model *still* cannot do the task. Then a stronger model is exactly the right move.

If you skip the second question, you may pay more per call for the same unfinished work, declared done in better prose. This series holds that the third case is rarer than it feels in the middle of a failing run.

---

## 5. A first look at the evidence

Can the harness really matter more than the model? This series grades the evidence with three words, and [post 04](hrn-004) argues each case in full. **Firm** means the same model on the same benchmark, before and after a change to the harness. **Controlled** means a comparison of scaffolds with the model and the tasks held fixed. **Reported** means a claim at second hand, which we cannot check.

### One model, two harnesses (firm)

In February 2026, Trivedy [reported](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) an experiment with LangChain's coding agent, `deepagents-cli`. The team kept the model fixed at `gpt-5.2-codex` and changed only the harness. On the benchmark Terminal-Bench 2.0, the agent went from 52.8% to 66.5%, a gain of 13.7 points. That took it from just outside the top 30 of the leaderboard into the top 5.

What does that mean in work done? [Terminal-Bench 2.0](https://www.tbench.ai/news/announcement-2-0) (7 November 2025) comes from Stanford University and the Laude Institute. It has 89 tasks, each run in its own container ([Merrill et al., 2026](https://arxiv.org/abs/2601.11868)), and its makers checked them by hand and with the help of models. It was meant to be hard: at its launch [Snorkel AI](https://snorkel.ai/blog/terminal-bench-2-0-raising-the-bar-for-ai-agent-evaluation/), a contributor, wrote of a "50% performance ceiling", which both scores exceed. On 89 tasks, 52.8% is the equivalent of about 47 tasks and 66.5% of about 59. (That is our arithmetic. A rate averaged over repeated trials need not be a whole number of tasks.)

![Two hollow cited marks on a Terminal-Bench 2.0 resolve-rate axis for one model, gpt-5.2-codex: the default harness at 52.8%, about 47 of 89 tasks, and the tuned harness at 66.5%, about 59, a firm gain of 13.7 points.](diagrams/03-same-model-gain.svg)

*Same model, same tasks. The harness was tuned on this benchmark, so the gain elsewhere may differ.*

> **Good to know.** Quote the score and not the rank, because a rank also depends on who else is on the list. And compare scores only within one version. [Version 2.1](https://www.tbench.ai/news/terminal-bench-2-1) repaired 28 of these 89 tasks in May 2026, and by December the site had reached version 4.1.

What did they change? The system prompt, the tools, the code around the calls, and how much the model reasons at each stage. Post 04 lists all seven changes. Three show what such changes look like:

- **Check before you leave.** The prompt told the agent to test its work, and code caught it on the way out to remind it of a last check. That is verification, against declaring victory early.
- **Know where you are.** At the start, code mapped the working directory and found the installed tools. That is context management.
- **Notice when you are stuck.** Code counted the edits to each file and, after a set number, suggested another approach. That works against doom loops.

### What it looks like in production

OpenAI's ["Harness engineering"](https://openai.com/index/harness-engineering/) describes an internal product built over five months with no manually written code. It reports about a million lines and roughly 1,500 merged pull requests, by a team that grew from three engineers to seven. The people designed the environment in which the agents worked. ([InfoQ](https://www.infoq.com/news/2026/02/openai-harness-engineering-codex) reports the five months and the million lines as well.)

> **Find the mistake.** A colleague writes: "OpenAI shipped a million lines this way. That proves that the harness matters more than the model." The million lines are quoted correctly. What is wrong?

<details>
<summary>Show the mistake</summary>

**There is nothing to compare with.** Nobody built the same product with another model, or with the same model in a poorer harness. So the account shows what such work looks like, and not how much of the result came from the harness. It is also a provider's report on its own project. That is why it carries no grade here.

</details>

### Softer claims

- **"Up to six times" (reported).** MindStudio's ["What Is Harness Engineering?"](https://www.mindstudio.ai/blog/what-is-harness-engineering) (8 May 2026) says that the same model can differ by up to six times across harness designs. It credits research at Stanford and Tsinghua, and it does not link the comparison. The direction agrees with the firm result.
- **"It's a configuration problem" (an opinion).** That is how HumanLayer's ["Skill Issue"](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents) (12 March 2026) explains why coding agents disappoint. Osmani sums it up: most failures come down to configuration and not to model weights. If that holds, most failures can be repaired in the harness.

> **Watch out.** Put "harnesses make models six times better" on a slide, and somebody will ask: six times what, on which benchmark? You will have no answer. Measure your own harness instead ([post 22](hrn-022)).

The two sides of the equation also shape each other. Osmani describes a loop and credits it to Trivedy: patterns that work in a harness are used in training the next models, which then get better at them. That is one reason why a model can feel different inside its own provider's harness. A small version of this runs inside one team. Osmani calls it the **ratchet**: every mistake becomes a rule ([post 10](hrn-010)).

---

## 6. What a harness gap costs, in tokens

A poor harness also shows on the bill. Take the stuck run of Section 3, with illustrative sizes, not measurements. The system prompt and the tool descriptions are 4,000 tokens. Each turn adds 1,200 tokens to the history, and the model writes 400.

> **Predict first.** On turn 1 the model reads 4,000 tokens. How many does it read on turn 12?
>
> - **A.** 1,200, because only the last step is new.
> - **B.** 5,200, the instructions and the last step.
> - **C.** 17,200, the instructions and all the steps so far.

<details>
<summary>Check your prediction</summary>

**C.** The model remembers nothing between calls, so the harness sends the whole history again each time. By turn 12 that is $4{,}000 + 11 \times 1{,}200 = 17{,}200$ tokens, more than four times as much as on turn 1, for the same failing edit.

</details>

In general, turn $n$ reads $4{,}000 + 1{,}200(n - 1)$ tokens. Each turn costs more than the one before, so over a long run the total grows roughly with the *square* of the number of turns. [`exit_cost.py`](codebox) runs our stuck model with one exit switched on at a time:

![A dashed illustrative curve of cumulative tokens against turn for the scripted doom loop, rising from 4,400 on turn 1 to 132,000 on turn 12, with marks where each exit stops it: no progress on turn 5 at 34,000, the budget on turn 6 at 44,400, the cap on turn 12.](diagrams/04-exit-cost.svg)

*The curve bends upwards because every turn reads all the turns before it again. The budget here is 40,000 tokens.*

The cap alone costs 3.88 times as much as the no-progress exit, for exactly the same result, which is nothing. And if you double the cap from 12 to 24, the waste grows 3.31 times, to 436,800 tokens.

<details>
<summary>Show the script's output</summary>

```text
exit enabled                                 fires  turn      read  written     total
iteration cap of 12, nothing else        max_iters    12   127,200    4,800   132,000
token budget of 40,000                      budget     6    42,000    2,400    44,400
no progress, window of 3               no_progress     5    32,000    2,000    34,000
iteration cap of 24, nothing else        max_iters    24   427,200    9,600   436,800
cap of 12 / no progress: 3.88 times
cap of 24 / cap of 12:   3.31 times
```

</details>

Notice *why* the no-progress exit is the cheapest here. A budget stops a run once it has become expensive. The no-progress exit stops it once it has become pointless, and in this run you can see that earlier. The exits do not replace each other: a run that tries something new and useless on every turn gets past the no-progress check, and then you are glad of the budget.

> **Tip.** Raising the cap because "it needed a few more turns" is the usual reflex. Look at the last turns first. If they are the same, more turns buy more of the same.

[Post 23](hrn-023) turns these tokens into money, with the discount for a history that the provider has cached. It argues that the number to watch is the cost of each *successful* run.

---

## 7. Where the harness ends

A definition that covers everything explains nothing. So what is *not* harness?

**The model is outside it.** Its weights, its training and the choice between two strong models all matter, and none of them is harness engineering. We come back to that choice in [post 04](hrn-004), once a harness gap has been ruled out, and in [post 20](hrn-020), because an SDK can tie you to one provider.

**Orchestration is above it.** Splitting work between several agents and merging the results is one layer up (Part IV), although our map of eleven components includes it.

> **Watch out.** Get one agent reliable before you add a second. Two agents without a no-progress exit are two doom loops, and now they can also overwrite each other's files.

**The environment is on the border, and the sources differ.** Trivedy's definition is wide: all code and configuration that is not the model. OpenAI's [account](https://openai.com/index/harness-engineering/) puts much of its work into the code repository itself. That means its structure, the checks of its continuous integration (CI), custom linters, and an `AGENTS.md` file that tells agents how to work there. It calls such work scaffolding.

In this series the harness is the runtime: the loop and the components around it. The repository is an *input* that the harness feeds to the model ([posts 08](hrn-008) and [10](hrn-010)). Both readings agree that the work lies outside the model, and where the wider one matters, we say so.

---

## 8. What this series covers

The 26 posts use plain Python and the providers' official SDKs. Like its sibling, the series is **framework-agnostic**: frameworks such as LangGraph appear only in [post 20](hrn-020), to compare their shapes, and we do not survey them all.

- **Part I, Foundations (posts 01 to 05):** this post, the eleven components, the loop and its four exits, the evidence, and the six failure modes: victory declaration, context anxiety, one-shotting, doom loop, silent drift and destructive action.
- **Part II, Core primitives (posts 06 to 10):** tools, skills and MCP, state on disk and in git, context management, and the ratchet.
- **Part III, Control and reliability (posts 11 to 15):** verification, the split into planner, generator and evaluator, hooks, permissions and sandboxes, and the human in the loop.
- **Part IV, Scale and orchestration (posts 16 to 20):** several agents, a shared repository, very long runs, loop engineering, and the SDKs.
- **Part V, Production and builds (posts 21 to 26):** observability, evaluation, costs, and three builds: a [minimal harness](hrn-024), the same one with [hooks, a sandbox, an approval gate and a sub-agent](hrn-025), and a [coding agent for long runs](hrn-026).

After Part I you can name the components, write a small loop with its four exits, judge a claim about harnesses, and recognise the six failure modes in a log.

## Case file: ninety-one stamps out of a hundred

The auction house below is invented, and so are its numbers. The rules come from this post.

You run the sales at a stamp auction house. An agent looks up each lot in the catalogues and drafts its description, and your expert signs it or sends it back. On 100 test lots, the expert signed 70 drafts unchanged.

A supplier offers you a package: a dearer model in a new harness, which checks each draft against the catalogue before it may finish. The model costs four times as much per lot. In the supplier's demonstration, on the same 100 lots, the expert signs 91. "You see," says the supplier, "it pays to buy the better model."

> **Case question 1.** What does the demonstration show?
>
> - **A.** The dearer model writes better descriptions than yours.
> - **B.** The new harness is better than yours, because it checks the drafts.
> - **C.** The package did better on these lots, and we cannot say which half of it did the work.

<details>
<summary>Check your answer</summary>

**C.** Both terms of `Agent = Model + Harness` changed at once. The supplier credits the model, and after this post you may be tempted to credit the harness. The 91 supports neither of you.

</details>

> **Case question 2.** The supplier allows you one more test before you decide. Which one do you ask for?
>
> - **A.** Your present model in the new harness, on the same 100 lots.
> - **B.** The whole package again, on the same 100 lots, to confirm the 91.
> - **C.** The whole package on 100 new lots, to see whether it holds up.

<details>
<summary>Check your answer</summary>

**A.** It holds the model and the lots fixed and changes only the harness, which is what makes a comparison *firm*. It also shows what you could have without the dearer model. Tests B and C are useful, and they still change both things at once.

</details>

The result comes back: your present model, in the new harness, gets 88 drafts signed. You read the 12 failures. In nine of them your expert had noted a repair on the back of the stamp, and the draft does not mention it. The logs show that this note was never in the request.

> **Case question 3.** What do you do about these nine?
>
> - **A.** Take the dearer model after all, because a stronger model misses less.
> - **B.** Put the expert's notes into the request, and test again.
> - **C.** Add a second agent that reads each draft and looks for missing repairs.

<details>
<summary>Check your answer</summary>

**B.** The first of the three questions already settles it: the information was not in the window, so this is a fault of the scaffold. No model can report a repair that nobody has told it about. The second agent would not know about it either, unless it gets the notes, and then the first one could have had them.

</details>

<details>
<summary>Close the case</summary>

You take the new harness, keep your model, and add the expert's notes to every request. On these lots, the new harness was worth 18 drafts. The dearer model added three more, at four times the price per lot, and on 100 lots a difference of three may be chance.

After the notes are in, you test again on new lots. If drafts still fail with the right facts in the request and the check in place, you will have a real reason to look at the dearer model. The expert goes on signing every draft.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Taking "harness engineering" for a new label on "context engineering", which is one part of it.
2. Building an agent when you could have listed the steps.
3. Repairing the prompt when the loop has no reason to stop.
4. Buying a bigger model before you have checked the scaffold and the harness.
5. Quoting a rank, or a "six times" that nobody can trace, as if it were a measurement.
6. Adding a second agent before the first one is reliable.

---

## Further reading

- Viv Trivedy, ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain blog, 10 March 2026): the origin of `Agent = Model + Harness` and of the line that names Section 2.
- Viv Trivedy, ["Improving Deep Agents with harness engineering"](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) (LangChain blog, 17 February 2026): the primary account of the move from 52.8% to 66.5%.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): the equation, the ratchet, and how models and harnesses are trained together.
- HumanLayer, ["Skill Issue: Harness Engineering for Coding Agents"](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents) (12 March 2026): the case for looking at the configuration first.
- Ryan Lopopolo, OpenAI, ["Harness engineering: leveraging Codex in an agent-first world"](https://openai.com/index/harness-engineering/) (11 February 2026), with [InfoQ's report of 21 February 2026](https://www.infoq.com/news/2026/02/openai-harness-engineering-codex): the production account, and the wider reading of Section 7.
- Anthropic Engineering, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (19 December 2024): workflows, agents and stopping conditions.
- Anthropic, [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview) (consulted in December 2026): the parts of Claude Code as a library.
- Faros AI, [guide to harness engineering](https://www.faros.ai/blog/harness-engineering) (22 May 2026): the three eras.
- Sergio Paniego and Aritra Roy Gosthipaty, ["Harness, Scaffold, and the AI Agent Terms Worth Getting Right"](https://huggingface.co/blog/agent-glossary) (Hugging Face blog, 25 May 2026): the vocabulary of Section 4.
- [Terminal-Bench 2.0](https://www.tbench.ai/news/announcement-2-0) (7 November 2025), with [Snorkel AI's write-up](https://snorkel.ai/blog/terminal-bench-2-0-raising-the-bar-for-ai-agent-evaluation/): the benchmark of Section 5. The [current version](https://www.tbench.ai/) has its own site.
- MindStudio, ["What Is Harness Engineering?"](https://www.mindstudio.ai/blog/what-is-harness-engineering) (8 May 2026): the reported "up to six times".

## What to read next

- **[Post 02 - The anatomy of a harness](hrn-002):** the eleven components, and the map that the rest of the series fills in.
- **[Post 04 - Why the harness beats the model: the evidence](hrn-004):** the evidence of Section 5, graded and argued in full.
