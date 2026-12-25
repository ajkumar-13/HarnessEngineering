# Harness Engineering

A free, framework-agnostic series of 26 posts on the machine built around a large language model (LLM) so that it can act autonomously and be trusted: the loop that drives the model, the tools it acts through, the state it keeps on disk, the verification that checks its work, the hooks that enforce rules deterministically, the permissions, sandboxes and approvals that bound what it can do, the orchestration and long-horizon patterns that scale it, and the observability and evaluation that let its owner see and improve it. The series is built on one equation, `Agent = Model + Harness`: the harness is everything that is not the model. It is the sequel to *Context Engineering*: context engineering decides what one model call sees, and harness engineering designs the runtime that makes the calls.

The examples are plain Python against the official provider SDKs. A framework or agent SDK appears in one post (post 20), and only to compare shapes; no framework is the subject of the series.

## What a reader builds

- A vocabulary that holds across the series: the eleven components of a harness (loop, tools, state, context management, memory, verification, hooks, permissions, orchestration, long-horizon patterns, observability), the four exits of the loop, the six agent failure modes, and the three grades of evidence for the claim that the harness matters more than the model.
- A reason-act-observe loop with layered exits, a validated tool schema, state kept on disk and under git with a handoff file, and a ratchet that turns each failure into a durable rule.
- A verification gate on the loop's final answer, blocking and reporting hooks, an allow-list sandbox, declarative permissions, and an approval gate placed where a checkpoint cannot undo the action.
- Three builds in Part V: a minimal agent harness, the same harness hardened with hooks, a sandbox, an approval gate and a sub-agent, and a long-running coding-agent harness that runs a written spec across many fresh contexts, traces each run and compares two configurations.

## The posts

### Part I - Foundations

After this part a reader can name the eleven components of a harness, write the minimal reason-act-observe loop with its four exits, grade the evidence that the harness is a bigger lever than the model, and diagnose six agent failure modes from a trace.

1. [01 - From context to harness: the third era](hrn-001)
2. [02 - The anatomy of a harness](hrn-002)
3. [03 - The agent loop: ReAct, control loops, and stopping](hrn-003)
4. [04 - Why the harness beats the model: the evidence](hrn-004)
5. [05 - Agent failure modes: victory declaration, context anxiety, doom loops](hrn-005)

### Part II - Core primitives

After this part a reader can design and validate a tool schema, load capability on demand without destroying the prompt cache, keep state on disk and under git with a handoff file, choose between offloading, clearing, compacting and resetting the context, and run a ratchet that turns each failure into a durable rule.

6. [06 - Tools as the agent's hands: bash, code, and schemas](hrn-006)
7. [07 - Skills and MCP in the runtime](hrn-007)
8. [08 - State and the filesystem: durable memory and git as state](hrn-008)
9. [09 - Context management inside the loop: compaction, offloading, resets](hrn-009)
10. [10 - Continual learning and the ratchet: every mistake becomes a rule](hrn-010)

### Part III - Control and reliability

After this part a reader can gate the loop's final-answer exit on ground truth, split planner, generator and evaluator with a sprint contract, write blocking and reporting hooks, bound a run with an allow-list sandbox and declarative permissions, and place approvals only where a checkpoint cannot undo the action.

11. [11 - Verification loops: tests, self-critique, fail-fast](hrn-011)
12. [12 - Planner, generator, evaluator: separating the roles](hrn-012)
13. [13 - Hooks and deterministic enforcement: guardrails as code](hrn-013)
14. [14 - Permissions, sandboxes, and security: the AI control plane](hrn-014)
15. [15 - Human-in-the-loop: approvals, interventions, async feedback](hrn-015)

### Part IV - Scale and orchestration

After this part a reader can choose a multi-agent topology and defend staying single-agent, run a leaderless swarm on a shared repository with file claims and worktrees, drive a task across many fresh contexts with a Ralph loop, compose loops with layered exits and budgets, and settle build-versus-buy against an SDK by measurement.

16. [16 - Multi-agent orchestration: topologies, and when not to](hrn-016)
17. [17 - Parallel agents on a shared repo: worktrees and task-claiming](hrn-017)
18. [18 - Long-horizon and multi-context execution: Ralph loops and context bridging](hrn-018)
19. [19 - Loop engineering: designing the loop that prompts the agent](hrn-019)
20. [20 - The SDK and framework landscape: Agent SDK, LangGraph, and peers](hrn-020)

### Part V - Production and builds

After this part a reader can instrument a run with OpenTelemetry spans, read a trace tree to the failing component, compare two harness configurations on a fixed task set and tell signal from sampling noise, price a run per successful task, and has assembled, hardened and run the three builds.

21. [21 - Observability and trace-driven repair: seeing what the harness did](hrn-021)
22. [22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B](hrn-022)
23. [23 - The economics of a harness and Harness-as-a-Service](hrn-023)
24. [24 - Build #1: a minimal agent harness from scratch](hrn-024)
25. [25 - Build #2: add hooks, sandbox, and sub-agents](hrn-025)
26. [26 - Capstone: a long-running, trusted coding-agent harness](hrn-026)

## Where to start

The posts are written to be read in order, and each one names the earlier posts it depends on. A reader with an hour reads [post 01](hrn-001), [post 02](hrn-002) and [post 03](hrn-003): why the discipline exists, the eleven components, and the loop with its exits. A reader who has finished *Context Engineering* can skim posts 01 and 02 and start at post 03. A reader building the internal platform that many agents run inside will find permissions, sandboxes, observability, evaluation and cost in posts 14 and 20 to 23.

## Before starting

The series assumes the reader can call a provider API with a tool definition and read its response, write Python at the level of a small package with tests, and use git from the command line. It takes *Context Engineering* as background for everything at the level of tokens (prompt caching, context rot, memory content, output evaluation, prompt injection at the token level), but every post is readable without it: each borrowed idea is restated in one paragraph where it is used. Post 07 looks at the Model Context Protocol (MCP) from the host's side; the protocol itself is the subject of *What The Hell is MCP?*, which no post requires.

## How a post is organised

Each post opens with a short summary, a one-minute version behind a click, its prerequisites, and what the reader will be able to do afterwards, then works through numbered sections from the question to the answer. Warnings and tips stand at the step where they matter, and questions along the way let the reader predict a result or find a mistake. Each post closes with a case to decide, a recap of the common pitfalls, further reading, and what to read next. Each part ends with a mystery case, a page of its own: something strange has happened, there are a few suspects, and seven to nine questions lead to the cause with the ideas of the part. Mechanism comes before name: a pattern is shown as a loop, a file, a gate or a hook in code before the field's name for it is given, and every named failure mode is tied to the component that fixes it. Every post uses the same vocabulary for the components, the exits and the failure modes. The figures read correctly in light and dark mode. Where a post has review questions, the series website shows them, with hints and explanations, beside the post.

## What is measured, and what is cited

Every cost, token count, test count, line count and benchmark figure in a post is labelled in the sentence that uses it: produced by a snippet or companion test the post names, cited to a dated source and linked to it, or marked illustrative. Claims that the harness is a bigger lever than the model are graded by the strength of their evidence (firm: the same model on the same benchmark; controlled: a comparison of scaffolds; reported: a multiple at one remove), and a reported multiple is never presented as a measured one. Cost arithmetic names the model tier and the published rate it uses, as of the date the post gives, and the posts tell the reader to re-derive it against current rates. Nearly every source is a 2025 or 2026 blog post, vendor document or preprint, and benchmark scores and prices move; each one is dated where it is quoted.

## The code

Every script a post names opens in that post's code panel: press Run and it prints the numbers the post quotes. The scripts need no key and call no model; a scripted stand-in plays the model where a post needs one.

Eight posts also carry a companion project, a small self-contained Python package with its own tests, shown in the same code panel:

| Companion | What it is | Post |
|---|---|---|
| Agent loop | a reason-act-observe loop with the four exits | [post 03](hrn-003) |
| Tools and bash | schema validation, a validate-then-dispatch registry, and one `bash` tool with a deny-list | [post 06](hrn-006) |
| Verification loop | a test-driven self-correction loop: generate, verify, retry | [post 11](hrn-011) |
| Hooks | a pre-tool deny-list and post-edit checks that gate a run | [post 13](hrn-013) |
| Parallel agents | a file-based task board with atomic claiming for a leaderless swarm | [post 17](hrn-017) |
| Minimal harness | Build #1: loop, tools, a verification gate and layered exits | [post 24](hrn-024) |
| Harness plus | Build #2: Build #1 with hooks, a sandbox, an approval gate, a sub-agent and tracing | [post 25](hrn-025) |
| Coding agent | the capstone: a spec run across many fresh contexts with an evaluator and a ratchet | [post 26](hrn-026) |

The eight suites hold 142 tests between them, and all 142 pass with no API key and no network. The three builds are teaching code: their posts show where the guards still fail and what to repair before a live model runs in them. Later posts reuse the earlier companions: the loop of post 03, for example, also drives scripts in posts 05, 19 and 21.

## The project

[night-shift](hrn-p01), after post 26, is a command-line program that lets a coding agent, a local model or a script work through a list of tasks while nobody watches. Each task has a check, every attempt is judged on a clean checkout, all earlier checks run again, and only what passes becomes a commit on a branch of its own. Its page tells how it was built, what was promised before the test and what was measured, and has a download with everything needed to run it. The example needs no model and no API key.

## The poster

[The poster](poster/one-page-of-harness-engineering.svg) puts the whole series on one sheet, drawn by hand: the equation the series is built on, the eleven components around the loop, how the loop stops, how it fails, the verifier ladder, what survives a context reset, a panel of costs from the posts, and the order to build a harness in. It reads in light and dark mode and prints at A2.

