# 20 - The SDK and framework landscape: Agent SDK, LangGraph, and peers

> **TL;DR.** You don't have to build a harness from nothing: several companies hand you one, or most of one. In this post we sort these kits into four shapes, and we look for the decisions that a kit has already made for you, because that is where the surprises are. Then we try to settle "which one is better?" with an experiment. The experiment is easy to run, and it is much easier to misread.

![A matrix of six components, loop, state, context management, hooks, permissions and orchestration, against the Claude Agent SDK, the OpenAI Agents SDK, LangGraph and the Codex harness. Each cell is marked built in, partial or left to you, as documented in December 2026.](diagrams/01-sdk-feature-matrix.svg)

*What four kits brought along on 24 December 2026, according to their own documentation. A sketch of the field, and one that ages quickly.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **A kit takes over the plumbing.** Your tools, rules, checks and tests stay your job.
- **Two questions sort any kit:** who owns the loop, and whose models does it run?
- **Defaults differ more than features.** Without a limit from you, one kit stops after 10 turns, one after 10,007 steps, and one not at all.
- **Look for the order in which permissions are checked.** What an early step approves, your careful check at the end never sees.
- **Start with a kit.** Build your own when you can name, in one sentence, what no kit can do.
- **Twenty tasks rarely settle it.** In our simulation, a harness that was truly 6.2 points better was recognised in about one experiment out of five.
- **The length of the adapter is the price of leaving.** Keep your tools free of the kit's own types.

**Have ten minutes?** Read [Section 5](#5-what-an-sdk-takes-away) for the defaults, [Section 7](#7-settle-it-by-measuring-not-by-arguing) for the experiment, and [Section 8](#8-portability-and-lock-in) for the way out.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 02 - The anatomy of a harness](hrn-002), the eleven components and the seam between a prebuilt harness and the custom layer.
>
> **Safe to skip?** You can skip this post if you can already say what each shape of agent SDK ships and takes away, find an SDK's documented permission order, and size a harness A/B before trusting its verdict.
>
> **After reading, you will be able to:**
>
> - List what an agent SDK ships as a prebuilt harness in the eleven-component vocabulary, and sort any option into four shapes along two axes.
> - Read a batteries-included SDK against a graph framework by the shape of the code, and name what each one takes away.
> - Audit an SDK's defaults before adopting it, starting from its stop conditions and its documented permission resolution order.
> - Pick the shape for a situation from an observable signal, price the build, and settle the choice with a paired A/B rather than an argument.
> - Keep the portable half of a harness portable, and place Harness-as-a-Service and agent-to-agent protocols beside the Model Context Protocol.

---

## 1. What an agent SDK provides

You are giving a speech at a wedding on Saturday, and you need a suit. The shop has one on the rail that fits rather well. A tailor would make one to your measurements, from a pattern of their own. Or you could buy four metres of cloth, and decide everything yourself.

You take the one from the rail. On Saturday you stand up, reach into the pocket for your speech, and find that the pocket is sewn shut. They often are, in new jackets. Nobody hid it from you, and nobody mentioned it either.

An agent **software development kit (SDK)** is a suit off the rail. It is the **prebuilt harness** of [post 02](hrn-002): the agent loop, tool dispatch, context management, hooks and a permission model. Most also bring sub-agents ([post 16](hrn-016)) and some kind of trace ([post 21](hrn-021)). This post is about choosing one, and about finding the pockets.

What the kit cannot bring is the **custom layer**: your tools, the rules in your memory file, your hooks, your evaluations, and the task. OpenAI draws the same seam for its own product: "Your application owns product context, business rules, and tools; Codex app-server provides the agent loop and sandboxed execution" (["Codex as a platform"](https://developers.openai.com/blog/codex-as-a-platform), 19 August 2026). So "just use an SDK" can be good advice. "Harness engineering is dead" does not follow from it.

### A team that did not write a loop

The best-known example comes from OpenAI itself (Ryan Lopopolo, ["Harness engineering: leveraging Codex in an agent-first world"](https://openai.com/index/harness-engineering/), 11 February 2026). A team started with an empty repository in late August 2025. Five months later it held "on the order of a million lines of code", all written by Codex, in "roughly 1,500 pull requests". Three engineers drove it at first and seven at the end, with "an average throughput of 3.5 PRs per engineer per day".

They used a ready-made harness, and most of what the article describes is custom layer. Its most useful story is a failure. "One big `AGENTS.md`" did not work, because "a giant instruction file crowds out the task, the code, and the relevant docs". A file of about 100 lines replaced it, a map that points into a `docs/` folder, and the team's own linters check that folder. No SDK brought that along ([post 10](hrn-010) explains why it works).

> **Watch out.** This is one team's report about its employer's product. Nothing was held fixed, so it earns none of the grades of [post 04](hrn-004) for a claim like "Codex is better". Lines and pull requests count output and not quality, and the article says that people "may review pull requests, but aren't required to". It also warns that its result "should not be assumed to generalize without similar investment".

---

## 2. Four shapes, and the two axes that sort the rest

Four shapes cover most of the field. (We checked all product details in this post on 24 December 2026.)

- **A batteries-included SDK: the suit off the rail.** The [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview) gives you "the same tools, agent loop, and context management that power Claude Code". You supply tools, options and a goal, and the loop is inside.
- **A code-first framework: made to measure.** The [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) offers "a very small set of primitives" that you combine in ordinary Python: agents, handoffs from one agent to another, and guardrails. It runs the loop, and you write the program around it.
- **A graph framework: the tailor's workshop.** [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) is "a low-level orchestration framework and runtime" that "does not prescribe prompts or agent architecture". You draw the loop yourself, as a graph of nodes and edges, on top of a layer that saves its state.
- **An open harness engine: a suit with its pattern published.** The Codex harness is [open source](https://learn.chatgpt.com/docs/open-source) under the Apache-2.0 licence. You can embed it through `codex exec` for single jobs, the Codex SDK for programs, or app-server for conversations that stay open. The models are not included: "model access and managed services remain separate" (["Codex as a platform"](https://developers.openai.com/blog/codex-as-a-platform)).

The roll of cloth is the fifth option, a harness of your own. We price it in Section 6.

There are many more: Google's Agent Development Kit, Pydantic AI, smolagents, CrewAI. A list is out of date within months. When Microsoft's [Agent Framework](https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/) reached version 1.0 in April 2026, it united two older kits, Semantic Kernel and AutoGen. Today [AutoGen](https://github.com/microsoft/autogen) is archived and gets no more security fixes.

Two questions last longer than any list: **how much of the loop the product owns**, and **whether it is tied to one provider's models**.

![Four cells on two axes. Columns: you draw the loop, or the product ships it. Rows: built for one provider's models, above, and built for any provider's models, below. Product's loop, one provider: the Claude Agent SDK and the Codex harness. Product's loop, any provider: the OpenAI Agents SDK and Deep Agents. Your loop, any provider: LangGraph and a harness of your own. Your loop, one provider: a loop over one client SDK, as in this series' projects.](diagrams/02-build-vs-buy.svg)

*Who owns the loop, and whose models does it run? With these two answers you can place a kit that did not exist when we drew this.*

Both kits in the top right corner can be pointed elsewhere. Claude models also come through several clouds, and Codex accepts other providers in its configuration. The OpenAI Agents SDK also starts with an OpenAI model, but it documents other providers as a normal choice. So the row is a judgement.

> **Good to know.** One company can sell several shapes. LangChain also makes [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview), which adds planning, sub-agents, file tools and context management on top of LangGraph. [Its documentation](https://docs.langchain.com/oss/python/concepts/products) calls Deep Agents and the Claude Agent SDK "harnesses", the OpenAI Agents SDK a "framework" and LangGraph a "runtime".

---

## 3. What each one actually ships

Each kit has its own words for things that you already know. This table is a dictionary and not a scorecard:

| Kit | Its own words | On our map |
|---|---|---|
| **Claude Agent SDK** | hooks such as `PreToolUse`; permission modes from `plan` to `bypassPermissions`; subagents; sessions that you can resume or fork; automatic compaction | hooks ([post 13](hrn-013)), permissions ([post 14](hrn-014)), orchestration, state, context management ([post 09](hrn-009)) |
| **OpenAI Agents SDK** | handoffs; guardrails, by default *in parallel* with the agent for its input, and around each call for tools; `needs_approval`; sessions; tracing; sandbox agents | orchestration, hooks, permissions ([post 15](hrn-015)), state ([post 08](hrn-008)), observability |
| **LangGraph** | nodes and edges; checkpointers, which save a snapshot "at each super-step", one tick of the graph; `interrupt()`; time travel | the loop, drawn by you ([post 03](hrn-003)); state; approval, as a pause |
| **Codex harness** | threads that you can start, resume and fork; compaction; hooks; sandbox and approval policy; subagents | loop, state, context management, hooks, permissions, orchestration |

The more useful column is the one that no vendor prints: what you do *not* get.

- **Batteries-included:** control over the path. If you need a branch that its loop does not have, it must fit into a hook or an option.
- **Code-first:** a check of the result. There are places for one, and you write it ([post 11](hrn-011)). An ordinary agent compacts long histories only if you ask for it; a sandbox agent does so by default.
- **Graph:** compaction, permission rules and a sandbox. It gives you a pause for a person, and nothing that says when to pause.
- **Open engine:** the models, and the vendor's hosted services. You can copy the engine. You cannot copy the tokens.

That explains the cells marked "partial" in the first figure. In the OpenAI Agents SDK, compaction for an ordinary agent is a [session wrapper](https://openai.github.io/openai-agents-python/sessions/) that you add, and approval is set [tool by tool](https://openai.github.io/openai-agents-python/human_in_the_loop/). In LangGraph, `interrupt()` holds a call for a person, without rules around it, and you draw a team of agents yourself.

> **Watch out.** "It can resume" depends on where the state is kept. LangGraph's `InMemorySaver` works beautifully in a test. But "When the process restarts, all checkpoints are lost" ([documentation](https://docs.langchain.com/oss/python/langgraph/persistence)). In production, use a checkpointer that writes to a database, and restart the process once to see.

---

## 4. The shape of the code

Here are two shapes side by side, as the vendors document them ([agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop), [graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)). The names of your own functions are left open, so this is for reading and not for running:

```python
# A: a batteries-included SDK owns the loop; the team supplies tools, options and a goal.
options = ClaudeAgentOptions(allowed_tools=["Read", "Edit", "Bash"], max_turns=30,
                             hooks={"PreToolUse": [HookMatcher(matcher="Bash", hooks=[deny_list], on_failure="block")]})
async for message in query(prompt="add a test for the parser and make it pass", options=options):
    ...

# B: a graph framework: the team draws the loop as nodes and edges.
graph = StateGraph(State)
graph.add_node("reason", call_model)
graph.add_node("act", run_tools)
graph.add_edge(START, "reason")
graph.add_edge("act", "reason")
graph.add_conditional_edges("reason", lambda s: "act" if s["tool_calls"] else END)
app = graph.compile(checkpointer=saver)
result = app.invoke({"task": "add a test for the parser and make it pass"},
                    config={"configurable": {"thread_id": "run-1"}})
```

A hides the loop. B makes you draw it, in eight statements. The last two are what you are paying for: `checkpointer` says where the state is saved, and `thread_id` says which run it belongs to. With them, the run can stop, be inspected, and go on later.

> **Watch out.** `allowed_tools` in block A sounds like a list of the tools that the agent may use. It is a list of the tools that *nobody is asked about*. Other tools still exist, and calls to them go on to the permission mode. With a bare `"Bash"` in the list, almost every shell command runs, and the deny-list hook is the main thing in its way ([post 13](hrn-013) shows how much such a hook misses).

[`two_shapes.py`](codebox) builds both shapes without a vendor's package. Shape A is the loop of the project from [post 24](hrn-024), and shape B is a small graph with a dictionary as its checkpointer. Both get the same scripted model, the same tool and the same task: which version does `config.txt` pin?

> **Predict first.** Shape B is also stopped before its tool call, and a second graph finishes the run from the saved state. How do the token counts of the two shapes compare?
>
> - **A.** They are the same.
> - **B.** The graph uses more, because it stopped and had to start again.
> - **C.** The loop uses more, because it keeps the whole history.

<details>
<summary>Check your prediction</summary>

**A.** Both make 2 model calls, with 296 input and 52 output tokens (counted with OpenAI's o200k_base). The model sees only the messages, and those are identical. It cannot tell whether a `while` loop or a graph has sent them. The second graph repeated nothing, because the first model call was already in the checkpoint.

</details>

<details>
<summary>Show the script's output</summary>

```text
task: Which version does config.txt pin? Answer with the version only.
shape A, a loop that owns the control flow: completed; 2 model calls, 296 input and 52 output tokens
shape B, a graph wired by hand: stopped before act with 2 checkpoints saved
  a fresh graph sharing only the checkpointer resumed it to END; 2 model calls, 296 input and 52 output tokens, 4 checkpoints
transcript of both: tool_use read_file {"path": "config.txt"} -> tool_result "name = parser\nversion = 2.4.1\n" -> answer 2.4.1
same transcript, same tokens: True
```

</details>

So a plain loop, drawn as a graph, is still a plain loop, now with a diagram. The extra lines earn their place when the path itself is special, or when a run has to stop at any step and come back.

---

## 5. What an SDK takes away

Now for the pockets. This series has made seven decisions with some care. A kit has already made them for you, so look each one up before you sign:

- **Stopping.** Which of the four exits does it have, and are its limits on?
- **Context.** When does it compact, and can you see what was dropped? If a summary loses the wrong thing, it looks like a model that forgot ([post 09](hrn-009)). Anthropic's page says that instructions from early in the conversation may be lost, and sends standing rules to `CLAUDE.md`.
- **Errors.** Does a failing tool come back as an observation ([post 06](hrn-006)), or does it end your program? Do retries count against the budget? In the Claude Agent SDK, a run that ends on a failed API request still carries the label `success`, next to a second field, `is_error`, that says true.
- **Permissions.** Can a rule look at the arguments, or only at the tool? In [post 15](hrn-015)'s example, looking at the arguments cut 34 requests per run to 3.
- **Hooks.** Which ones can *stop* a call? One that runs afterwards writes a report ([post 13](hrn-013)).
- **The trace.** Can you tell a refusal from a success ([post 14](hrn-014))? And where is the trace sent?
- **The pace.** How often does it break your code? The OpenAI Agents SDK went from 0.20 to 0.30 between August and December 2026, and [its changelog](https://openai.github.io/openai-agents-python/release/) lists changes to check for four of those versions.

### Stopping

> **Predict first.** Your agent runs on the Claude Agent SDK and finishes a job in about 25 turns. You move it to the OpenAI Agents SDK. You never set a limit on turns, and you don't set one now. What happens?
>
> - **A.** It works as before, because no limit was set.
> - **B.** It breaks off with an error after 10 turns.
> - **C.** It runs on after the job is done, because nothing tells it to stop.

<details>
<summary>Check your prediction</summary>

**B.** The new kit has a limit that you did not set. In answer C, the final answer still ends the run: that is exit (1), and both kits have it. The opposite move is the more expensive surprise. There, a run that never finishes has lost the limit that used to catch it, and nobody told you that it was there.

</details>

| Kit | If you set no limit | At the limit |
|---|---|---|
| Claude Agent SDK | no limit on turns or on money | a result marked `error_max_turns` or `error_max_budget_usd`, with a session that you can resume |
| OpenAI Agents SDK | [10 turns](https://openai.github.io/openai-agents-python/running_agents/) | raises `MaxTurnsExceeded`, unless you pass a handler |
| LangGraph | [10,007 super-steps](https://docs.langchain.com/oss/python/langgraph/graph-api) | raises `GraphRecursionError` |

For Codex, we found no limit on turns in the pages that we read.

The budget needs a second look too. The Claude Agent SDK compares the money spent with your cap *after* each response, so "Spend can therefore pass the cap by up to the cost of that one response", plus whatever running sub-agents still spend ([agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)). [Post 19](hrn-019) reserves the money before the call.

### Permissions, and the order that decides

The Claude Agent SDK checks a tool call in [six steps](https://code.claude.com/docs/en/agent-sdk/permissions): hooks, deny rules, ask rules, the permission mode, allow rules, and last your own function, the `canUseTool` callback. The order matters more than the list. Deny rules come before the mode, so they hold even in `bypassPermissions`. The callback comes at the end, and "Auto-approved tools never reach `canUseTool`". Checks that you put only there are "silently bypassed".

You already met the consequence in block A. Suppose that you add a careful callback to it, one that reads each shell command. The bare `"Bash"` in `allowed_tools` approves the command one step earlier, and your function is hardly ever called. A check for *every* call belongs in a hook, and the hook needs `on_failure="block"`. Without it, a check that crashes [lets the call go on](https://code.claude.com/docs/en/agent-sdk/hooks) to the next steps, and here `"Bash"` approves it ([post 13](hrn-013)).

The mode has a default as well. Claude Code in the terminal now starts in `auto` mode, where a classifier model judges risky calls ([post 15](hrn-015)). The SDK runs the same engine and starts in `default` mode. There, a call that needs approval is refused if neither a rule, a hook nor a callback approves it.

So look for the documented **order** in any kit. If there is none, the order still exists, and you will find it out in production.

> **Find the mistake.** A team uses the OpenAI Agents SDK, with an input guardrail that recognises harmful requests. "If somebody asks for something harmful, the guardrail stops the run," they write, "so no tool ever runs for such a request." They changed no settings. Look at the table in Section 3. What is wrong?

<details>
<summary>Show the mistake</summary>

**The guard and the agent start at the same time.** By default an input guardrail runs in parallel, to save time. When it raises the alarm, "the agent may have already consumed tokens and executed tools before being cancelled" ([guardrails](https://openai.github.io/openai-agents-python/guardrails/)). With `run_in_parallel=False` the agent waits for the verdict. The verdict can still be wrong, so a dangerous tool needs a check of its own.

</details>

### Where the trace goes

The OpenAI Agents SDK records a trace of each run from the start, which is good practice. By default it also [sends that trace to OpenAI](https://openai.github.io/openai-agents-python/tracing/), with the inputs and outputs of model and tool calls in it. If your tools read customer data, this pocket matters: a setting leaves the contents out, another switches tracing off, and you can send traces elsewhere.

> **Tip.** Write the seven answers on one page, with the version of the kit and the date. At the next upgrade, check that page first. Then you compare defaults with defaults, and not with your memory.

---

## 6. Which shape a team is in

Start with a kit. Your own harness has to earn its place. "Do we need unusual control flow?" invites an opinion, so look for something that you can observe:

| What you observe | Shape | What it costs |
|---|---|---|
| One model in production, and no concrete plan to change it | that provider's SDK, as the first thing to measure | portability |
| You keep fighting the kit's loop, or need a path that it does not have | a graph framework | compaction, permissions and the sandbox become your job |
| You want an agent, with its sandbox, inside your own product | an open engine | integration work, and you still rent the model |
| Nobody can name a feature that you would miss | a batteries-included SDK | the decisions of Section 5 |
| No kit can do what you need, and you can say what in one sentence | your own | the sum below, and the upkeep |

The first row says "measure". A provider's kit carries the habits that its models were trained with. That makes it a good first candidate and not a sure winner ([post 04](hrn-004)).

### What a roll of cloth costs

This series builds two harnesses from scratch, so we can count. [`build_cost.py`](codebox) reads their files:

```text
Build #1: 520 implementation lines, 138 test lines, 10 tests
Build #2: 728 implementation lines, 233 test lines, 13 tests
union: Build #2's 728 implementation lines plus Build #1's 75-line verifier = 803
```

[Build #1](hrn-024) has a loop, tools, a verification gate and four exits. [Build #2](hrn-025) adds hooks, a sandbox, approvals, a sub-agent and a trace. Both contain a loop and a tool registry, so you cannot add them up. Build #2 lacks only the verifier. Together they come to 803 lines, comments included, and still have no compaction, no retries, no documented order of permissions and no client for the Model Context Protocol (MCP). Kits bring most of that along.

Eight hundred lines sounds cheap. The dear part does not show in the count. An early Build #2 checked the first word of a command and then gave the whole string to a shell, so `echo hi; curl http://evil.example` went through. Its trace recorded every refusal of the sandbox as `ok`. All tests passed. In a widely used kit, somebody else has probably met such a bug before you.

So build one to *understand* the kits, which is why posts 24 to 26 exist. Think twice before you ship it.

---

## 7. Settle it by measuring, not by arguing

The matrix at the top cannot tell you which kit solves *your* tasks. An A/B test can: keep the model and the tasks fixed, change only the harness, and compare. Two numbers matter most, the **resolved rate**, which is the share of runs that solve their task, and the **cost per resolved task**. Agents are not repeatable, so run each task several times, with different **seeds**, the starting points of chance.

[`harness_ab.py`](codebox) does this in miniature, on 20 tasks with 5 seeds each. Harness A takes the model's first answer. Harness B checks that the answer appears in the file that the agent has read, and allows one retry if it does not. The model is a stand-in whose errors we have set ourselves, so we know what no real team knows: B is truly better, by 6.2 points.

| | Resolved | Cost per resolved task |
|---|---|---|
| Harness A | 66 of 100 runs | $0.00174 |
| Harness B | 67 of 100 runs | $0.00191 |

One point, instead of 6.2. And B costs 10% more for each solved task.

![Two panels computed by the post's scripts. Left, twenty tasks as rows, each a dot at B's resolved count minus A's, out of five seeds: ten on zero, five to the right and five to the left. Right, the measured lift of 1.0 point with its 95 percent interval from minus 8.3 to plus 10.3 points, crossing zero, the true lift of 6.2 points, and a table: A resolved 66 of 100 runs and B 67.](diagrams/03-harness-ab.svg)

*One experiment. B won five tasks and lost five, although it is at least as good as A on every single one.*

How sure are we? The five runs of one task resemble each other, because the task is easy or hard for both harnesses. So we do not count 100 independent runs. We take the difference *per task*, and compute the interval from those 20 differences. This is the **paired** comparison. It gives a 95% interval from −8.3 to +10.3 points, so this experiment cannot say which harness is better.

<details>
<summary>Show the script's output, and where its numbers come from</summary>

```text
20 tasks x 5 seeds = 100 runs per arm; the model is held fixed
arm  resolved   rate  tokens/run  cost/run   cost/resolved  seconds/run
  A   66/100   66.0%         366  $0.00115  $0.00174         4.1
  B   67/100   67.0%         419  $0.00128  $0.00191         4.5
per task, resolved of 5 (A/B): 5/5 5/5 5/5 5/4 5/5 5/3 4/4 4/4 3/3 3/4 4/5 3/3 3/5 2/1 3/3 3/3 3/2 0/2 1/0 0/1
B-only wins 5, A-only wins 5, ties 10; sign test p = 1.00
measured lift +1.0 points; naive standard error 6.7 points (runs as independent), paired by task 4.5 points
95% interval on the paired lift: -8.3 to +10.3 points
true lift, from the stand-in's definition: +6.2 points
verdict: not callable; detecting the true lift four times in five would take about 83 tasks
```

The costs are illustrative: tokens counted with o200k_base, at the rates of Claude Sonnet 5.6, 2 dollars per million input tokens and 10 per million output tokens ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)), without the model's thinking. The seconds are simulated. The sign test asks whether five wins against five could be a coin toss. It answers yes.

Four in ten of the stand-in's errors are invented values, which B's check catches. The others are values copied from the wrong line, and those pass the check.

</details>

### The same experiment, a thousand times

Perhaps we were unlucky. A computer can repeat the whole experiment with fresh luck, and count how often it finds the truth.

> **Predict first.** B is truly better by 6.2 points. We run the experiment 1,000 times, with 20 tasks and 5 seeds each. In how many does the 95% interval lie above zero, so that you could call B better?
>
> - **A.** About 950
> - **B.** About 500
> - **C.** About 200

<details>
<summary>Check your prediction</summary>

**C.** It is 18%. The 95% belongs to a different question: how often the interval contains the true value. How often you *notice* a real difference is called the **power** of the test, and it depends on the size of the difference, the spread between tasks and the number of tasks. Here you would miss a real improvement about four times out of five.

</details>

[`ab_power.py`](codebox) prints this:

```text
1000 experiments per row, 5 seeds per task; true lift +6.2 points
tasks  B called better  B not ahead  mean lift when called
   20              18%          15%           +13.8 points
   83              61%           1%            +7.7 points
  124              80%           0%            +6.7 points
   20               3%          52%           +12.0 points  (no true lift: A against A)
```

So a small sample cannot show three things:

- **That there is no difference.** "Not significant" after 20 tasks is what you usually get when B is better by this little.
- **How big the difference is.** The lucky 18% report a lift of almost 14 points, more than twice the truth. With few tasks, only an exaggerated result gets past the test.
- **How many tasks you need.** Our single experiment recommended 83. It took that from its own 20 differences, which happened to lie close together. At 83 tasks, the power is 61%. For the usual 80% you need about 124.

> **Tip.** Decide the number of tasks and the smallest difference that you care about *before* the first run. If you look after every ten tasks and stop as soon as the interval clears zero, chance gets many tries.

All this describes our stand-in. Your tasks have their own spread, and a real set must resemble your real work. [Post 22](hrn-022) does this at full size. And if you compare the kits of two vendors, each with its own model, you are testing two pairs. The result belongs to the pair.

---

## 8. Portability and lock-in

One day you may want to leave. What can you take with you?

A tool is a function and a schema that describes it. Both are yours. Only the **adapter**, the lines that hand them to the harness, belongs to the kit. In `two_shapes.py`, one `read_file` serves both shapes, and these are the two adapters:

```python
# Adapter A: a harness that takes a tool list and runs the loop itself.
registry = ToolRegistry([Tool(READ_FILE["name"], READ_FILE["description"],
                              READ_FILE["input_schema"], read_file)])


# Adapter B: a graph framework, where the same function becomes one node.
def act(state: dict) -> dict:
    call = state["pending"]
    return {**state, "pending": None,
            "messages": state["messages"] + [tool_result(call, read_file(call.input))]}
```

<details>
<summary>Show the half that does not change</summary>

```python
# The portable half: a plain function and the schema that describes it.
def read_file(args: dict) -> str:
    return (WORKDIR / args["path"]).read_text(encoding="utf-8")


READ_FILE = {
    "name": "read_file",
    "description": "Read a UTF-8 text file and return its contents.",
    "input_schema": {"type": "object",
                     "properties": {"path": {"type": "string"}},
                     "required": ["path"], "additionalProperties": False},
}
```

`Tool` and `ToolRegistry` are types of the project from post 24.

</details>

**The length of the adapter is the switching cost** of this tool. You can keep it short from the first day:

- **Write tools as plain functions.** If every tool takes the kit's own context object, you will rewrite every tool.
- **Write hooks as plain rules** over a tool's name and arguments, with a thin wrapper for the kit.
- **Keep the memory file, the evaluations and the tasks outside,** as files of your own.
- **Put a shared capability behind an MCP server.** Any host that speaks MCP can call it, and the Claude Agent SDK, the OpenAI Agents SDK and Codex all do ([post 07](hrn-007); [the architecture](mcp-002) in *What The Hell is MCP?*). The server does not change when you move.

The tools will move. That they work as well in the new loop is a hope, until you run your tasks again.

> **Good to know.** An open licence helps in one direction. If the maker of an open engine takes a turn that you dislike, you can keep your copy, and its upkeep. The models are not in the repository, so that dependency stays.

---

## 9. Harness-as-a-Service, and the layer beside MCP

You can also rent the suit. In September 2025 [Vivek Trivedy](https://www.vtrivedy.com/posts/claude-code-sdk-haas-harness-as-a-service) described a shift from the "LLM API (chat style endpoints) to the Harness API (customizable runtimes)", and named it **Harness-as-a-Service** (HaaS). (LLM stands for large language model.) [Addy Osmani](https://addyosmani.com/blog/agent-harness-engineering/) put it as moving from APIs "which give you a completion" to APIs "which give you a runtime".

The furthest step is a harness that the vendor also runs. Anthropic offers [Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview), in beta, with the agent's sandbox in its cloud or on your own machines. LangChain runs its Deep Agents as [LangSmith Managed Agents](https://docs.langchain.com/langsmith/python/managed-agents-overview). You have no loop to maintain, and you get a bill for running it. So "build or buy?" gains a third answer, and [post 23](hrn-023) does the sums.

### Agents that talk to other agents

MCP connects an agent *down*, to its tools and data. A second protocol connects it *sideways*. **Agent2Agent (A2A)** standardises "how independent, often opaque, AI agents communicate and collaborate with each other as peers" ([specification](https://a2a-protocol.org/latest/specification/), version 1.0). An agent publishes a card that says what it can do and how to reach it. Others read the card and hand it tasks, without seeing how it works inside. That agent may well use MCP for its own tools.

Both protocols now have the same neutral home, the Agentic AI Foundation, which the Linux Foundation hosts. MCP came in [December 2025](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation), and its [current version](https://modelcontextprotocol.io/docs/learn/versioning) is dated 28 July 2026. Google launched A2A in April 2025 and gave it to the Linux Foundation that June. Version 1.0 followed in March 2026, and in August it [joined MCP](https://aaif.io/blog/a2a-joins-aaif). You need it when an agent has to work with one that you do not control. Inside your own system, a file or a function call is often enough ([post 16](hrn-016)).

---

## 10. Make it run

The four scripts in the [code panel](codebox) call no model. In `harness_ab.py`, look at the row of results per task before you read the verdict. `ab_power.py` takes a few seconds.

## Case file: eleven tonnes at the gate

The cooperative and its numbers are invented. The rules come from this post.

You run the office of a wine-growers' cooperative with 140 members. In September they all want to deliver at once. A harvest assistant is supposed to help: a grower writes how ripe the grapes are, the assistant looks into the plan of the presses and proposes a time, and the cellar master confirms. That can take until the next morning, because in September the cellar master is rarely at a desk. The server restarts every night at two.

It is the beginning of August, and three colleagues have three opinions about the kit.

> **Case question 1.** Which test do you run first?
>
> - **A.** Leave one request waiting for the cellar master, restart the server, and see whether it is still there.
> - **B.** Count the built-in features of each kit, and take the longest list.
> - **C.** Give 20 old requests to each kit, and take the one that solves more.

<details>
<summary>Check your answer</summary>

**A.** Waiting overnight is the one thing that this assistant must do, and a kit that cannot do it is out, however well it writes. The test takes an hour and has a clear answer. The list says "sessions" and not where they are kept. The 20 requests come later, and Section 7 tells you what to expect from them.

</details>

A graph framework with a database behind it passes. Other kits can keep a request overnight as well, but this is the one that a colleague knows. In the first trial week, the assistant works with last year's requests. One node of the graph writes the reservation into the plan of the presses, and then calls `interrupt()` to wait for the cellar master. When the answer comes, the node runs again *from its beginning*, as the [documentation](https://docs.langchain.com/oss/python/langgraph/interrupts) says. On Thursday the plan shows two loads of eleven tonnes for one grower who has one trailer.

> **Case question 2.** What do you change?
>
> - **A.** The checkpointer, because it has lost the first reservation.
> - **B.** The prompt: "Never book the same delivery twice."
> - **C.** The graph: one node asks, and the next one writes after the yes.

<details>
<summary>Check your answer</summary>

**C.** The node wrote before it paused, so resuming wrote again. Ask first, and nothing happens before the yes. The checkpointer did its work, or the run could not have gone on. And the model has made no mistake, so no prompt can repair this one. For safety, let the plan itself refuse a second entry with the same delivery number.

</details>

Now come the 20 old requests, with five runs each, on the new graph and on a colleague's home-made loop with the same model. The graph is ahead by 9 points. The paired 95% interval goes from −2 to +20.

> **Case question 3.** What do you write to the board?
>
> - **A.** "The graph solves 9 points more of our requests."
> - **B.** "The graph may be slightly worse or much better. The trial does not decide this."
> - **C.** "There is no difference in quality between the two."

<details>
<summary>Check your answer</summary>

**B.** The interval contains zero, small losses and large gains. Answer A sells the middle of the interval as a fact, and answer C takes "not shown" for "not there". The board can still decide, for a reason that you did test: the graph keeps a waiting request through the night.

</details>

<details>
<summary>Close the case</summary>

The cooperative takes the graph. The functions that read the plan and write to it know nothing about graphs, so they can move to another kit. You set a limit of 40 steps, because the default would let a confused run go on for thousands. The office gets one page with seven answers, a version number and a date.

What you do not know is whether the new assistant answers better. You keep collecting requests during the harvest, and after a few hundred you can ask again. On the second Monday of September, the first trailer stands at the gate at seven, with eleven tonnes, once.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Expecting a kit to bring your rules, your checks and your tests.
2. Taking over the defaults for limits, permissions and traces without reading them.
3. Putting a safety check at the last step, behind a rule that has already said yes.
4. Trusting a run to resume without having restarted the process.
5. Calling a winner, a tie or a sample size after twenty tasks.
6. Writing every tool against the types of one kit.

---

## Further reading

- Anthropic, Claude Agent SDK: ["How the agent loop works"](https://code.claude.com/docs/en/agent-sdk/agent-loop), ["Configure permissions"](https://code.claude.com/docs/en/agent-sdk/permissions) and the [hooks guide](https://code.claude.com/docs/en/agent-sdk/hooks). Its [help page on plans](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) says what your own use is billed to; a product for others needs an API key, unless Anthropic has agreed to something else.
- OpenAI, [Agents SDK documentation](https://openai.github.io/openai-agents-python/), and ["Codex as a platform"](https://developers.openai.com/blog/codex-as-a-platform) (19 August 2026) with the [`openai/codex`](https://github.com/openai/codex) repository, public since April 2025.
- LangChain, LangGraph: ["Persistence"](https://docs.langchain.com/oss/python/langgraph/persistence), ["Checkpointers"](https://docs.langchain.com/oss/python/langgraph/checkpointers) and ["Interrupts"](https://docs.langchain.com/oss/python/langgraph/interrupts).
- Ryan Lopopolo, ["Harness engineering"](https://openai.com/index/harness-engineering/) (OpenAI, 11 February 2026): the custom layer of one team, in detail.
- Dmytro Struk and Shawn Henry, [migrating to Microsoft's Agent Framework](https://devblogs.microsoft.com/semantic-kernel/migrate-your-semantic-kernel-and-autogen-projects-to-microsoft-agent-framework-release-candidate/) (19 February 2026): "the successor to Semantic Kernel and AutoGen".
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub): the section "Reference Implementations" is the list that this post does not try to be.

---

## What to read next

- **[Post 21 - Observability and trace-driven repair: seeing what the harness did](hrn-021):** how to see what a harness did at each step, whoever built it.
- **[Post 22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B](hrn-022):** the experiment of Section 7 with enough tasks to reach a verdict.
