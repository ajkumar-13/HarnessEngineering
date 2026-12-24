# 02 - The anatomy of a harness

> **TL;DR.** "My agent is flaky" tells you that something is wrong and not where. In this post we draw a map of the **harness**, everything in an agent that is not the model, and give each of its eleven parts one job that you can check. Then we use the map: to turn a complaint into a place to look, to see how little a harness can get by with, and to find out which parts you can take over ready-made and which nobody will write for you.

![The component map: the loop at the centre with reason, act and observe; tools, state, context management and memory on the left; verification, hooks, permissions and observability on the right; orchestration and long-horizon patterns along the foot of a frame around the whole. Each card has a few words on its job, such as "what it can do" for tools.](diagrams/01-component-map.svg)

*Eleven components, numbered 01 to 11. The loop is in the middle, the parts that feed it are on the left, and the parts that govern it are on the right. The two at the bottom work at a larger scale than one run. Orange stands for an action, green for something that is kept, and purple for a gate that can say no. Blue is the model, and grey has no meaning of its own.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **A complaint needs an address.** Once you can name the component that fails, you know what to change.
- **There are eleven components.** The loop (01) is the core. Tools, state, context management and memory (02 to 05) feed it. Verification, hooks, permissions and observability (06 to 08 and 11) govern it. Orchestration and long-horizon patterns (09, 10) work at a larger scale.
- **Four of them make a harness.** By one published definition these are the loop, tools, context management and control, which we file under verification. The other seven are standard and optional.
- **More information, or a rule?** If the agent lacked something, look at the feeding side. If it did something that a rule or a check should have stopped, look at the governing side.
- **One agent is the default.** In Anthropic's data an agent uses about 4 times the tokens of a chat, and a multi-agent system about 15 times.
- **You inherit the mechanism and write the policy.** A kit ships a permission model. It cannot know what your agent must not touch.

**Have ten minutes?** Read [Section 4](#4-what-is-constitutive-and-what-is-merely-standard) for the smallest harness, [Section 8](#8-reading-the-map-as-a-diagnostic) for the lookup table, and [Section 9](#9-prebuilt-against-custom-which-parts-a-team-builds) for what you have to build yourself.

</details>

> **Before you start.** You need no code for this post.
>
> **Prerequisites:** [Post 01 - From context to harness: the third era](hrn-001).
>
> **Safe to skip?** You can skip this post if you can already name the eleven components and the group of each, say which four make a system a harness, and tell the mechanism that a software development kit (SDK) ships from the policy that you write on it.
>
> **After reading, you will be able to:**
>
> - List the eleven components of a harness by number and name, in their groups: the loop, four that feed the model, four that govern it, two at larger scale.
> - Say which four components make a system a harness and which seven are standard but optional, and name what a system missing one of the four is.
> - Read the map as a lookup: turn a complaint into the failure mode, the component to change and the post that treats it.
> - Separate the prebuilt harness inherited from an SDK from the custom layer a team adds, as mechanism against policy.
> - Explain why one agent is the default before orchestration, pricing the coordination tax from the cited token multipliers.

---

## 1. The question: why does a harness need a map?

A caravan rolls into the repair yard, and its owner says: "It leaks." Nobody in the yard orders a new caravan. Somebody asks where the carpet is wet, climbs up, and looks at the roof light, then the window seals, then the awning rail. A caravan has a limited number of places where water gets in, and the yard knows them all.

Upstairs in the office, an agent writes the repair quotes. It reads the inspection notes, looks up parts, adds the hours, and emails the owner. This morning the office tells you: "The agent is flaky. Can we get a better model?"

That is "it leaks", followed by an order for a new caravan. A bigger model may be the answer, but [post 01](hrn-001) took a first look at the evidence that the harness can be the bigger lever. So let's ask where the carpet is wet. For that, we need to know the places.

The map at the top has a centre and three groups. The centre is the **loop**, which makes a system an agent instead of a single call to a large language model (LLM). Four components **feed** the model: they give it information and abilities. Four **govern** it: they decide what it may do, and they record what it did. Two work at a larger **scale** than one running agent.

That is already enough for a first diagnosis.

> **Predict first.** The agent quotes a wheel at last year's price. It has no access to the current price list, so it wrote down a price that the model remembered. In which group is the part to change first?
>
> - **A.** The feeding side
> - **B.** The governing side
> - **C.** The larger scale

<details>
<summary>Check your prediction</summary>

**A.** The agent lacked something: a way to look up the price. A check against the current list, on the governing side, is a good idea too, and it could have stopped the quote. But the agent would still not know the right price, so it would be stopped every time.

</details>

> **Good to know.** Two kinds of numbers appear from here on. A two-digit number such as 02 is a component, as in the figure. "Post 06" is a post of this series. So component 02 is explained in post 06, and nothing has gone wrong.

### How this fits the rings of post 01

Post 01 drew four rings inside each other: model, scaffold, harness, orchestration. The rings say *what kind of thing* something is, and the eleven components say *what it is made of*. System prompts, tool descriptions and what is remembered between steps are **written** in the scaffold ring and **carried out** in the harness ring. That is why context management (04) and memory (05) are on our map. Orchestration (09) lives one ring above the harness, so we put it in the group at a larger scale.

---

## 2. Why eleven, and what other taxonomies count

Nothing is sacred about eleven. Other authors divide the same ground differently: Addy Osmani lists [6 things that a harness includes](https://addyosmani.com/blog/agent-harness-engineering/), Viv Trivedy of LangChain derives [6 capabilities](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness), Databricks names 8 building blocks, and the ai-boost reading list has 12 headings. The eleven names and the three groups are this series' own.

The lists differ mostly in how finely they cut. Databricks puts guardrails and human approval in one block. We keep hooks (07) and permissions (08) apart, because they fail in different ways: a hook that never fires is a bug in your code, and a permission that is too broad is a bug in your policy. Trivedy starts from behaviour, "Behavior we want (or want to fix) → Harness Design to help the model achieve this", so each part of that list is there because of something that the model cannot do alone.

Two of our boundaries are drawn on purpose:

- **Hooks (07)** stand alone because code that runs at a fixed point is a different mechanism from a list of what is allowed. Among these sources only Trivedy and Osmani list them, in nearly the same words: "Hooks/Middleware for deterministic execution" and "Hooks and middleware for deterministic execution".
- **Long-horizon patterns (10)** have a heading of their own only with Trivedy, and with Osmani, who follows Trivedy. We keep them apart from context management (04) because starting afresh from a written specification is a different operation from shrinking the **window**, the text that the model can read in one call.

If you would rather merge those two, do. The map still works with nine. What matters is that the parts have names.

<details>
<summary>Show how the other lists fit on this map</summary>

| Source | How it counts | What it names that this map does not | Where that lands here |
|---|---|---|---|
| This series | 11 components around one loop, with orchestration at the larger scale | n/a | n/a |
| Osmani (19 April 2026) | 6 things a harness includes | System prompts and instruction files; bundled infrastructure (filesystem, sandbox, browser) | Prompts and instruction files are written in the scaffold ([post 01](hrn-001)); the infrastructure is split over state (03), permissions (08) and tools (02) |
| Databricks (2026) | 8 building blocks | System prompts; guardrails and human-in-the-loop controls as one block | System prompts are written in the scaffold; human approval is a *policy* on permissions (08), and has post 15 to itself |
| Trivedy, LangChain (10 March 2026) | 6 capabilities, derived backwards from behaviour | Sandboxes together with executing and verifying work; "Battling Context Rot" as a heading | Verification (06) and permissions (08) divide the first; context rot is the problem that context management (04) exists to solve |
| ai-boost (2026) | 12 "Design Primitives" headings | Planning and task decomposition; debugging and developer experience; human-in-the-loop | Planning is a *shape* of the loop, in posts 12 and 19; debugging is what observability (11) buys you; human-in-the-loop is post 15 |

</details>

---

## 3. The core: the loop

Let's watch the yard's agent write one quote. The model reads the inspection notes and asks for the price of a roof light. The harness looks it up and hands back the answer. The model reads it and asks for the next part. This cycle of **reason, act, observe** is component **01, the loop**. Its pattern comes from the ReAct paper ([Yao et al., 2022](https://arxiv.org/abs/2210.03629)), and [post 03](hrn-003) is all about it.

It looks like plumbing, and the interesting question is **when it stops**. A loop that never stops burns money. A loop that stops too early sends out half a quote. A well-built one has four exits, with the same numbers in every post:

1. **Final answer.** The model says that it is finished. This is the exit we want, and verification then confirms it.
2. **Iteration cap.** A hard limit on the number of turns.
3. **Budget.** A limit in tokens or in seconds.
4. **No progress.** Several turns in a row have changed nothing.

This series argues that many agent failures are faults in stopping and not in reasoning. That claim rests on named failures and not on a measurement.

---

## 4. What is constitutive, and what is merely standard

A caravan without a cooker is still a caravan. Without wheels it is a shed. So which parts can a harness lose before it becomes something else?

One paper gives a precise answer (de Macedo, ["What makes a harness a harness"](https://arxiv.org/abs/2606.10106), 8 June 2026). It names four conditions and calls a system an agent harness if and only if it meets all four while it runs. In our terms these parts are **constitutive**: they make the thing what it is. The paper also says what a system is when one of them is missing.

| Condition, in the paper's words | On our map | Without it, you have |
|---|---|---|
| "an agent loop that interleaves reasoning, action, and observation" | 01 loop | a generator that answers once, or a fixed pipeline |
| "a tool interface that lets the model perceive and alter the environment" | 02 tools | an isolated model, or an SDK with no loop built on it yet |
| "context management that decides what enters and leaves the model's window" | 04 context management | a naive wrapper that piles up history |
| "control mechanisms, that is, limits, verification, and deterministic actions" | 06 verification | a demo that trusts the model's word |

The last row is a loose fit, and the choice is ours. The paper's "limits" are the exits of our loop, and its "deterministic actions" overlap with hooks (07). We file the condition under verification, its fullest form. The paper asks for less: "a cap on tool calls or a deterministic check passes".

The other seven components are standard in production, and optional by this definition. A harness also needs no team of agents, no training, no particular model and no user interface: "a harness can be a faceless library". Six known harnesses pass the test, as expected (Claude Code, the Codex command-line interface (CLI), Aider, Cline, OpenHands and SWE-agent), and inline autocomplete and a fixed pipeline fail it. The author also used it to separate a harness from its neighbours, such as a framework or an SDK. [Post 20](hrn-020) comes back to those two.

The third condition is stricter than it looks.

> **Predict first.** The yard's agent keeps its whole conversation. When that gets too long for the window, the program cuts off the oldest messages. Does this meet the third condition?
>
> - **A.** Yes, because old messages leave the window and new ones enter.
> - **B.** Yes, as long as it cuts before the window is full.
> - **C.** No, because nothing looks at what is being cut.

<details>
<summary>Check your prediction</summary>

**C.** The oldest message holds the inspection notes, so on a long quote the agent forgets which caravan it is working on. The paper asks for a decision that depends on the content of the task: "A mechanical cut by size fails the test". Answer B only changes the moment at which the notes are lost.

</details>

> **Watch out.** This is the condition that demos leave out, because a short run does not miss it. The paper is firm that managing the window is "not a luxury reserved for long tasks", and that without it "there is no viable loop".

---

## 5. Four components that feed the model

These four decide what the model knows and can do on each turn. Here the series meets its sibling, *Context Engineering*. That one designs a single call, and we design the machine around the calls. Back to the yard, with one real job for each component.

**02, tools: what it can do.** The agent can open the notes, search the parts catalogue and send an email. By 2026 the common advice is a small set of general tools, above all a command line and code execution, and not a long list of narrow ones. A model can combine general tools into actions that nobody prepared. In Osmani's words, "bash plus code execution has become the default general-purpose strategy for autonomous problem solving". Skills and Model Context Protocol (MCP) servers add tools while the agent runs ([post 07](hrn-007)).

**03, state: the work, saved on disk.** The half-finished quote is a file. The window is small and expensive, and a disk is large and cheap. If the files are kept under the version control system **git**, the agent can also track its progress, roll back an error and try things on a branch.

**04, context management: what is in view right now.** Search the catalogue for "seal" and you get two thousand lines. Leave them in the window, and the notes about the rotten floor drown. Models tend to get worse as the window fills, which is called *context rot* ([context failure modes](ctx-006) in *Context Engineering*). [Post 09](hrn-009) sets out four remedies, and the ones that lose least come first:

- **Offload:** write the two thousand lines to a file, and hand the model the path.
- **Clear:** drop tool results that have already been used.
- **Compact:** replace the older turns with a summary.
- **Reset:** start with an empty window and a handoff file. Osmani credits this one to Anthropic.

**05, memory: what it still knows next week.** "We charge labour in half hours." The office said so on Monday, and a new session on Tuesday starts without it. A memory file is read at the start of every session. If each failure adds a rule to it, the harness gets better over time. We call that habit **the ratchet** ([post 10](hrn-010)).

> **Tip.** To tell 04 from 05, ask when the agent forgot. Within one run, look at context management. Between two runs, look at memory.

---

## 6. Four components that govern the model

The feeding side makes the agent capable. This side makes it something that you would leave alone over a weekend.

**06, verification: is the work right?** Code adds up the lines of the quote and compares the result with the total. Such a check can find an error at the step that made it, before later steps build on it. The motto is HumanLayer's, as Osmani reports it: "success is silent, failures are verbose". A passed check says nothing, and a failed one goes back into the loop with all its details ([post 11](hrn-011)).

**07, hooks: rules that do not depend on the model.** A hook is code that runs at a fixed point, for example before a tool call. In the yard, no email leaves through the email tool before the total has been checked, whatever the model thinks of that. Osmani's examples come from coding: run the type check, the linter and the tests after every edit, block `rm -rf`, `git push --force` and `DROP TABLE`, and ask for approval before opening a pull request or pushing to `main` ([post 13](hrn-013)).

> **Watch out.** A line in the memory file is a request. The model reads it, and on a long run it can still drift away from it, with the rule sitting in the file all the time. If breaking the rule costs you something, let a hook enforce it as well.

**08, permissions: what it may touch.** The agent may read the catalogue and may not change it. It works in a **sandbox**, an isolated workspace where it can act "without affecting anything outside the environment" (Databricks, 2026). That limits the damage of a mistake, and of a **prompt injection**, an instruction that somebody has hidden in a text the agent reads ([post 14](hrn-014)). It does not stop the misuse of what is allowed, such as sending email. Which actions need a person's approval is a policy on this component ([post 15](hrn-015)).

**11, observability: what happened in there?** A quote went out without tax. Did the agent never look up the rate, or did it lose the rate later? A **trace** answers that. It records the inputs, outputs, tokens, times and tool calls of a run, the work of any sub-agents, and the reason why the loop stopped ([post 21](hrn-021)). An open problem that Trivedy names goes one step further: agents that analyse their own traces to find faults in their harness.

> **Find the mistake.** A colleague plans the work: "Observability is number 11 on the map and comes nineteen posts from now. We get the agent working first, and add the trace at the end." What is wrong with this plan?

<details>
<summary>Show the mistake</summary>

**The numbers are an order for teaching and not for building.** Tracing is easiest to explain when there is a whole harness to trace. But "getting the agent working" means finding out why it fails, and without a trace you guess, from the first run on.

</details>

---

## 7. Two components that operate at larger scale

The last two are not about one agent in one window.

**10, long-horizon patterns: work that outgrows the window.** The yard wants its whole paper catalogue typed in, which takes many sessions. The harness starts each one with a fresh window, a written specification and the files on disk, and goes on where the last one stopped. The simplest form is the **Ralph loop** ([Huntley, 2025](https://ghuntley.com/ralph/); [post 18](hrn-018)). Designing such loops is called loop engineering ([post 19](hrn-019)).

**09, orchestration: several agents, one job.** A harness drives one model through its loop. An orchestrator coordinates several agents, one level up ([post 16](hrn-016)). That sounds like the natural next step for any agent that disappoints. Anthropic's ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) advises "finding the simplest solution possible, and only increasing complexity when needed" (2024). So we start with one agent, and there is a price tag to back that up.

### What several agents cost

Anthropic built a multi-agent system for research and published what it used (13 June 2025): "agents typically use about 4× more tokens than chat interactions, and multi-agent systems use about 15× more tokens than chats". Let's apply that to an illustrative task whose chat form costs 40,000 tokens. [`coordination_tax.py`](codebox) does the sums:

```text
shape                          multiplier    tokens  above chat
one chat                               1x    40,000           0
single agent in a loop                 4x   160,000     120,000
orchestrator with sub-agents          15x   600,000     560,000
coordination tax, orchestrator over single agent: 440,000 tokens, 11 chats
```

![Three dashed illustrative bars on one token axis: one chat at 40,000 tokens, a single agent in a loop at 160,000 and an orchestrator with sub-agents at 600,000, with the 440,000-token gap between the last two marked as the coordination tax.](diagrams/02-coordination-tax.svg)

*The multipliers are Anthropic's, and the task of 40,000 tokens is illustrative. You pay the gap whether or not the answer gets better.*

The **coordination tax** is the gap between the last two rows: $15 \times 40{,}000 - 4 \times 40{,}000 = 440{,}000$ tokens, eleven chats' worth. Treat it as a rough size. The multipliers are typical values from one company's data, and not one task measured both ways.

> **Predict first.** The yard has three jobs, and a budget for several agents on one of them. Which job has the best claim?
>
> - **A.** A quote for one caravan, where new wiring decides which panels have to come off, and the panels decide the hours.
> - **B.** The search for a cooker that is no longer made, at forty dealers, each with a website of its own.
> - **C.** Quotes in which the agent keeps forgetting the tax.

<details>
<summary>Check your prediction</summary>

**B.** Forty separate searches do not need to know of each other, and together they may not fit in one window. In job A each part waits for the result of another, so several agents would mostly send messages. Job C needs a check on one agent. Three agents can forget the tax as well.

</details>

The same report shows why people pay. In its tests on BrowseComp, a benchmark for finding things on the web, token usage "by itself explains 80% of the variance" in performance. On Anthropic's own research evaluation, Claude Opus 4 leading a team of Claude Sonnet 4 sub-agents "outperformed single-agent Claude Opus 4 by 90.2%". Anthropic's own reading is that such systems work mainly because they spend enough tokens.

The report also says where that works: such systems "excel especially for breadth-first queries", with several independent directions at once. It counts most coding tasks as a poorer fit. For narrower work, take one agent with sub-tasks. A shaky agent does not get steadier when you run four of it.

---

## 8. Reading the map as a diagnostic

Now we can do for the agent what the yard does for a caravan. Take the sentence that somebody says, find the group, then the component. The table does this for the six failure modes of [post 05](hrn-005), and for the complaint that arrives when nobody kept a trace.

| What you hear | Failure mode (post 05) | Group | Component to change | Treated in |
|---|---|---|---|---|
| "It said it was done, and it wasn't." | victory declaration | governs | 06 verification, on exit (1) | [post 11](hrn-011) |
| "It wraps up early in a long run, with steps still open." | context anxiety | feeds | 04 context management: compact or reset | [post 09](hrn-009) |
| "It tried the whole thing in one go and made a mess." | one-shotting | governs | 06 verification: separate planner, generator and evaluator | [post 12](hrn-012) |
| "It has been going in circles for twenty minutes." | doom loop | core | 01 loop: the no-progress exit (4) | [post 03](hrn-003) |
| "It keeps ignoring a convention the team agreed last week." | silent drift | feeds, then governs | 05 memory file, enforced by a 07 hook | [post 10](hrn-010) |
| "It ran a force-push nobody asked for." | destructive action | governs | 07 deny-list hook, plus an 08 sandbox | [post 14](hrn-014) |
| "It failed, and nobody can say where." | none | governs | 11 observability | [post 21](hrn-021) |

Two rows are easy to misread. "It wraps up early" sounds like a weak model, and it is often a crowded window: the same model was thorough an hour ago. The model matters too: Anthropic [reports](https://www.anthropic.com/engineering/harness-design-long-running-apps) that Claude Opus 4.5 largely stopped rushing to finish, so its harness could do without resets. In the last row, the complaint does not point to the part that failed. It points to the part that is missing.

For everything that the table does not cover, ask what would have prevented the failure:

- **Information or an ability that the agent lacked?** Look at the feeding side.
- **A rule or a check that holds whatever the model decides?** Look at the governing side.
- **Another agent?** Look at the coordination tax first.

This is Trivedy's method read backwards. Trivedy goes from the behaviour we want to a harness, and we go from the behaviour we got back to the part.

> **Watch out.** The usual mix-up is a feeding repair for a governing problem. The agent sends quotes that nobody checked, so somebody adds a paragraph about careful work to the prompt. The next quote is as wrong as the last one, and every call now costs a little more.

---

## 9. Prebuilt against custom: which parts a team builds

The yard does not build caravans from raw steel. It takes the chassis as it comes and fits what the customer needs. Harnesses work in the same way, and the map has a seam down the middle:

- **The prebuilt harness** is what a tool or SDK brings along. Claude Code, Codex and the Claude Agent SDK ship a loop, tool dispatch (the code that runs the tool a model asks for), context management, a hook system, a permission model and some form of trace. Other kits ship fewer of these, and [post 20](hrn-020) compares them.
- **The custom harness** is what you add: your conventions in a memory file, your own tools, your evaluations, your hooks, your sandbox policy. This series argues that most of the reliability comes from here, because no vendor can write it for you.

![Two columns split by a dashed seam: the mechanism an SDK ships (tool dispatch, hook system, permission model, loop, context management, trace format) and the policy you write (your tools, hooks, sandbox policy, memory file and evaluations), with arrows pairing tool dispatch, the hook system and the permission model with their custom counterparts.](diagrams/03-prebuilt-custom-seam.svg)

*Tools, hooks and permissions appear on both sides. The kit ships the machinery, and you decide what it does.*

Three components stand on both sides, and that is the point of the figure. The SDK gives you a *hook system*, and you write the *hooks*. It gives you a *permission model*, and you write the *rules*. It gives you *tool dispatch*, and you write the *tools*. The mechanism is inherited, and the policy is yours. Evaluations stand on your side alone. They are not one of the eleven components, because they test the whole harness from outside ([post 22](hrn-022)).

> **Find the mistake.** Two yards compare their agents. "We use the same SDK as you, in the same version, with the same model. So our agent is as safe as yours." What did they forget to compare?

<details>
<summary>Show the mistake</summary>

**The policy.** Both have the same permission model. In one yard it lets the agent write in a single folder. In the other, somebody was tired of approving things and allowed everything. The name of the SDK does not tell you which yard you are in.

</details>

### Three questions about ownership

For any component, ask:

1. **Does the mechanism differ between the tasks in your organisation?** If not, inherit it. Few teams have a loop so special that they should write their own.
2. **Would it fail silently if you got it wrong?** If yes, own the policy and test it. A permission that is too broad gives no error message, and neither does a hook that never fires.
3. **Could a competitor copy it from your public documentation?** If yes, treat it as prebuilt. If not, it is yours: your conventions, your evaluations, your rules.

### The smallest one in this series

[Post 24](hrn-024) builds a harness from scratch and inherits nothing. Three of its four modules are components from our map:

```text
minimal_harness/
├── harness.py    # 01  the loop, and its four layered exits
├── tools.py      # 02  schema-validated registry, deny-listed bash
├── verify.py     # 06  the verification gate
└── models.py     #     the provider seam; ScriptedModel keeps it offline
```

In `harness.py` the four exits are the values of `StopReason`: `completed`, `max_iters`, `budget` and `no_progress`. If the loop was given a verifier, it returns `completed` only for an answer that has passed it.

Now hold this listing against the four conditions of Section 4. One of them has no module. Our small examples get by, because a default limit of 12 iterations keeps them short. But by the letter of the definition, our first harness is not one yet.

The project of [post 25](hrn-025) adds five small modules: `hooks.py` (07), `sandbox.py` (08), `approval.py` (the policy of post 15 on 08), `observe.py` (11) and `subagent.py` (09). Both projects run offline with a scripted model.

In practice, harness engineering is rarely "write a loop". You choose a good prebuilt harness, and then you build the custom layer that makes it trustworthy for your task. We write a loop once anyway, because then you know what the prebuilt ones do for you.

---

## 10. A mature harness, decoded

Does the map hold for something large? Osmani's article shows a picture of Claude Code's architecture, drawn by Fareed Khan. Osmani calls it "the clearest public picture I've seen of a mature harness" and labels it *estimated*. It has seven layers around a central loop, and each of them finds a place on our map:

| Layer, in the estimate | What the estimate puts there | Components of the map |
|---|---|---|
| Input | the user interface, a session manager, a permission gate | 08 permissions |
| Knowledge | a skill registry, a context compressor, a task graph, a memory store | 02 tools, 03 state, 04 context management, 05 memory |
| Integration | the MCP runtime and external servers | 02 tools, extended at runtime |
| Execution | tool dispatch, a streaming runtime, a prompt cache | 01 loop, 02 tools |
| Output | verified task results | 06 verification, implied by "verified" |
| Observability | an event bus and a background executor | 11 observability |
| Multi-agent | sub-agent spawning, teammate mailboxes, a finite-state machine (FSM) protocol, an autonomous board, a worktree isolator | 09 orchestration |

Two components have no layer: hooks (07), which Osmani places behind the permission gate, and long-horizon patterns (10). That does not mean that Claude Code lacks them. Its documentation describes hooks at length. A layer diagram sorts by where code runs, and our map sorts by what job it does.

> **Watch out.** Do not take this table into a design review as "how Claude Code is built". It is one observer's estimate and not a drawing published by the vendor.

What you can take from it is the shape. A harness that ships is not one clever prompt. It is a set of parts with seams between them, and the seams are what the map is for: you can change one part and leave the others alone. If a new check forces changes in four other places, the parts have grown together, and it is time to separate them.

---

## 11. How the rest of the series fills in the map

This index links each number on the map to its post.

| # | Component | Group | Treated in | Part |
|---|---|---|---|---|
| 01 | Loop | core | [post 03](hrn-003) | I |
| 02 | Tools | feeds | [post 06](hrn-006) | II |
| 03 | State | feeds | [post 08](hrn-008) | II |
| 04 | Context management | feeds | [post 09](hrn-009) | II |
| 05 | Memory | feeds | [post 10](hrn-010) | II |
| 06 | Verification | governs | [post 11](hrn-011) | III |
| 07 | Hooks | governs | [post 13](hrn-013) | III |
| 08 | Permissions | governs | [post 14](hrn-014) | III |
| 09 | Orchestration | scale | [post 16](hrn-016) | IV |
| 10 | Long-horizon patterns | scale | [post 18](hrn-018) | IV |
| 11 | Observability | governs | [post 21](hrn-021) | V |

The other posts work with the map as a whole:

- **Components combined:** tools that arrive at runtime ([post 07](hrn-007)), one loop split into roles ([post 12](hrn-012)), a person's approval ([post 15](hrn-015)), many agents that coordinate through one repository ([post 17](hrn-017)), and the loop that drives everything else ([post 19](hrn-019)).
- **The discipline around them:** the evidence ([post 04](hrn-004)), the failures ([post 05](hrn-005)), buying or building ([post 20](hrn-020)), evaluation ([post 22](hrn-022)) and cost ([post 23](hrn-023)).
- **Working code:** posts 24 to 26 put the parts together.

## Case file: oregano, twice

The magazine below is invented, and so are its numbers. The rules come from this post.

You run the technical side of a small crossword magazine. An agent fills the grids. It has a loop, a dictionary of 90,000 words as a file, a tool to write into the grid, and a cap of 60 turns. When the conversation gets too long, the program drops the oldest messages. Nothing checks the finished puzzle except a tired editor.

This week 31 readers wrote in. OREGANO is the answer at 7 down, and again at 19 across. You open the trace of that run:

- **Turn 2:** the agent writes OREGANO at 7 down.
- **Turn 9:** it prints a third of the dictionary into its window.
- **Turn 10:** the program drops the oldest messages, among them turn 2.
- **Turn 24:** it writes OREGANO at 19 across and notes: "a fresh word, not used so far".

> **Case question 1.** Which component should you change first, so that the agent stops losing track of its words?
>
> - **A.** 05, memory: it has forgotten what it did.
> - **B.** 02, tools: it needs a better dictionary.
> - **C.** 04, context management: the word left the window in the middle of the run.

<details>
<summary>Check your answer</summary>

**C.** Everything happened within one run, so no memory between sessions is involved. A mechanical cut threw away the one thing that mattered. Offload the dictionary, so that a search returns a few words and not thirty thousand, and keep the list of used answers in a file that the agent reads on each turn. The dictionary itself was fine.

</details>

> **Case question 2.** A consultant offers three agents, each filling a third of the grid at the same time, and a fourth to lead them. "Three windows, three times the room." What do you say?
>
> - **A.** No: the words cross each other, so the thirds depend on one another.
> - **B.** Yes: each window then holds only a third of the grid.
> - **C.** Yes, once the lead agent has a larger model.

<details>
<summary>Check your answer</summary>

**A.** In a crossword, each letter that you write limits the words that cross it. This is the opposite of breadth-first work. You would pay the coordination tax for agents that wait for each other, and two of them could still pick OREGANO. The room in the window was lost to a dictionary and not to the grid.

</details>

> **Case question 3.** Next month the magazine moves to an SDK. Which part will you still have to write and test yourself?
>
> - **A.** The loop, because yours is tuned to 60 turns.
> - **B.** The check that no answer appears twice and that each answer fits its squares.
> - **C.** The format in which each run is recorded.

<details>
<summary>Check your answer</summary>

**B.** No vendor knows the rules of your crossword, and a missing check gives no error message. You would hear about it from 31 readers. The number of turns is a setting on an inherited loop. The format of the trace does not differ between your tasks, so take the one that comes with the kit.

</details>

<details>
<summary>Close the case</summary>

You decline the three agents. The dictionary goes behind a search, the used answers go into a file, and a check in code runs before a puzzle may leave for the printer. When the SDK arrives, the loop is replaced and the check moves in unchanged.

Before the next issue you run the agent on ten old puzzles and read the traces. One trace explained one mistake. Whether it was the only place that leaks, you will know after that.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Asking for a bigger model before asking which component failed.
2. Repairing a governing problem with more information, or trusting a line in a memory file to enforce a rule.
3. Leaving context management out because the short demonstrations go well.
4. Adding agents to work whose parts depend on each other.
5. Counting the SDK as the whole harness, and never writing the policy.
6. Adding the trace last, because it has the last number.

---

## Further reading

- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (personal blog, 19 April 2026; reposted on O'Reilly Radar, 15 May 2026, with the author's permission): the six things a harness includes, the ratchet, the hook examples, and the estimated picture of Claude Code by Fareed Khan. The two postings are one article and not two sources.
- Viv Trivedy, ["The Anatomy of an Agent Harness"](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness) (LangChain blog, 10 March 2026): six capabilities derived backwards from the behaviour we want, and the origin of `Agent = Model + Harness`.
- Sanderson Oliveira de Macedo, ["What makes a harness a harness: necessary and sufficient conditions for an agent harness"](https://arxiv.org/abs/2606.10106) (arXiv:2606.10106, 8 June 2026): the four conditions, the test, and the boundaries against frameworks, SDKs and orchestrators.
- Databricks, ["What is an AI Agent Harness?"](https://www.databricks.com/blog/ai-harness) (Databricks blog, 2026): the same ground in eight building blocks.
- ai-boost, ["awesome-harness-engineering"](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a community reading list with twelve headings under "Design Primitives".
- Anthropic, ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents) (19 December 2024): the simplest solution first, and the difference between a workflow and an agent.
- Anthropic, ["How we built our multi-agent research system"](https://www.anthropic.com/engineering/multi-agent-research-system) (13 June 2025): the 4× and 15× multipliers, and the results that people pay them for.
- Yao et al., ["ReAct: Synergizing Reasoning and Acting in Language Models"](https://arxiv.org/abs/2210.03629) (arXiv, 2022; ICLR 2023): the reason, act, observe loop.

## What to read next

- **[Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003):** the core of the map, and the four exits.
- **[Post 20 - The SDK and framework landscape: Agent SDK, LangGraph, and peers](hrn-020):** buying or building, with each kind of product described in the eleven components.
