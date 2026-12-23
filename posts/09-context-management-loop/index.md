# 09 - Context management inside the loop: compaction, offloading, resets

> **TL;DR.** An agent carries everything it has seen into every call, so a long run slowly buries its own goal. In this post we build four moves that take weight off again: **offload**, **clear**, **compact** and **reset**. We order them like the rungs of a **ladder**, from the one that loses nothing to the one that throws the whole window away. The awkward part is the bill, because a move that makes the request shorter can make it dearer.

![A line chart of input tokens per model call over 140 calls of one generated run. The unmanaged run climbs in steps at each build log and passes the illustrative 200,000-token window at call 54. The managed run offloads the six build logs at the tool boundary, clears spent results at calls 97 and 123 after crossing the soft trigger, and compacts at call 138 on the hard trigger, falling to 8,447 tokens.](diagrams/01-window-timeline.svg)

*The same generated run, sent twice. The two triggers are explained in Section 5.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Offload first.** Write a huge output to disk before it enters the history, and leave a pointer. Nothing is lost, and the prompt cache is not touched.
- **Clear what you can fetch again.** Old file reads and searches become one-line stubs. A payment or a live reading must not, because "run it again" would be a lie.
- **Compact rarely, and then deeply.** At the prices of Claude Sonnet 4.6, shrinking 160,000 tokens to 25,000 pays for itself after 4.2 calls, and shrinking them to 130,000 needs 62.5. Where cache reads are cheaper, both take longer.
- **Cut between a tool result and the next call.** A cut that separates a call from its result makes the next request invalid.
- **Reset when a shorter history is not enough.** Only what is on disk survives, and the new window knows only what the handoff tells it.
- **Fewer tokens is not the same as a smaller bill.** Each rewrite of the history is stored in the cache again, at a premium.
- **Measure it.** In one controlled comparison, a lighter window cut the cost by about half for most models, and one of the five setups then solved fewer tasks (36.4% instead of 40.4%).

**Have ten minutes?** Read [Section 4](#4-clear-retire-spent-tool-results-nearly-lossless) for what is safe to clear, [Section 5](#5-compact-summarise-the-older-turns-lossy) for the cut, and [Section 7](#7-what-each-move-costs-the-prompt-cache) for the bill.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 08 - State and the filesystem: durable memory and git as state](hrn-008).
>
> **Safe to skip?** You can skip this post if you can already offload, clear, compact and reset a long run, cut a message history without separating a tool call from its result, and work out what a compaction costs with a prompt cache.
>
> **After reading, you will be able to:**
>
> - Tell context rot from a healthy long run by reading the window fill and the tool-result share of each call in a trace.
> - Run the ladder offload, clear, compact and reset in order of cost, say what each loses, and record its tokens and cache reuse.
> - Compact a message history under a written information-loss budget without orphaning a tool result.
> - Price a clear or a compaction against the prompt cache, and explain why one deep compaction beats several shallow ones.
> - Keep bytes out of the cached prefix, and choose the cheapest rung that works, including the case where clearing is wrong.

---

## 1. The question: how does a running harness keep its window from rotting?

It is day nine on the long trail, and your rucksack weighs more than on day one. In it are a brass bell for your aunt, eleven empty tins, and a guidebook of 900 pages, of which you need the next forty. You walk slower every day. This morning you missed a turning, because the map was somewhere under the tins.

So you sit down and sort. The bell goes home by post, and you keep the receipt. The tins go into the bin. The useful part of the guidebook goes onto one sheet of paper. And if all that is not enough, you can leave the whole rucksack at the hut and walk on with an empty one and a good note in your pocket.

An agent's window is that rucksack. The harness sends the whole history again on every call ([post 03](hrn-003)), and each turn adds the model's words and the output of a tool. How fast it fills depends on what the tools return, and much less on how many turns have passed.

A heavy window does more than cost money. Models tend to get worse as it fills, which is called **context rot** ([context failure modes](ctx-006) in *Context Engineering*). They also use the middle of a long window less well than its ends ([how LLMs read context](ctx-003) in *Context Engineering*). Chroma's report (Hong, Troynikov and Huber, 14 July 2025) tested 18 large language models (LLMs) and found that performance degrades with length, "often in surprising and non-uniform ways", even on simple tasks. Those were single prompts and not running agents.

> **Good to know.** Context rot is not **context anxiety** ([post 05](hrn-005)). With rot, the work gets worse as the window fills. With anxiety, the model stops early, because it believes that the window is nearly full.

What can the harness do? It can sort the rucksack, because [post 08](hrn-008) gave it a place outside the window: the disk.

---

## 2. Reading the window: telling rot from a live run

Before we move anything, we have to see the weight. Five signals tell you what is going on, and all of them can be recorded on each call of a trace ([post 21](hrn-021)):

| Signal | What to record | What it tells you |
|---|---|---|
| **Window fill** | all input tokens, cached ones included, divided by the limit you allow | whether it is time to act; every trigger below reads this number |
| **Tool-result share** | tokens of tool results, as a share of the input | high: offload or clear; low: the history itself is the weight, so compact |
| **Re-read rate** | how often an unchanged file is read again | the agent has lost sight of something it knew |
| **Turn length against fill** | output tokens per turn | turns that shrink as the window fills are one shape of context anxiety |
| **Edits applied** | results cleared and tokens freed | whether your policy did anything at all |

> **Predict first.** Run A has filled 40% of its window. In the last ten turns it has read the same unchanged file four times. Run B stands at 78%, reads nothing twice, and finishes a step on every turn. Which one looks more like context rot?
>
> - **A.** Run B, because it is much closer to the limit.
> - **B.** Run A, although its window is less than half full.
> - **C.** Neither, because rot begins only when the window is full.

<details>
<summary>Check your prediction</summary>

**B.** Fill tells you how much room is left, and not how good the work is. Run A keeps asking for something it already has, which is a symptom. Run B is a healthy long run. It will soon need more room, and that is a different problem. Rot can start long before the limit.

</details>

The tool-result share is the one to add first, because it chooses the move. This post's scripts all use one generated run: a coding agent, 140 turns, and six failed builds that print 2,000 lines each. Sent as one request, it is 72% tool results, and most of those are build logs. That points at a cheap repair. Nobody has measured a cut-off for "high", so judge it for each run.

---

## 3. Offload: move a big output out (lossless)

The first move is the parcel home. A build prints 2,000 lines. The agent needs three of them now, and without help it carries all the others to the end of the run.

**Tool-output offloading** puts the output on disk before the model sees it. Addy Osmani's ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026) describes it: "The harness keeps the head and tail tokens above a threshold and offloads the full output to the filesystem, where the agent can read it on demand". The window gets a **pointer**: a short note that says where the rest is. This is the heart of [`offload.py`](codebox):

```python
def offload_if_big(output, scratch, name, *, limit=4000):
    """A large tool output goes to disk; the window gets a pointer instead."""
    if len(output) <= limit:
        return output
    root = Path(scratch).resolve()
    path = (root / SAFE.sub("_", name)).resolve()
    if root not in path.parents:          # a model-supplied name must not escape
        raise ValueError("offload path escapes the scratch directory")
    root.mkdir(parents=True, exist_ok=True)
    path.write_text(output, encoding="utf-8")
    lines = output.splitlines()
    return (f"[offloaded {len(lines)} lines to {path.name}; read it, or grep it "
            f"for the pattern you want]\nfirst 15 lines:\n"
            + "\n".join(lines[:15])
            + "\nlast 15 lines:\n" + "\n".join(lines[-15:]))
```

In our run, a build log of 35,907 tokens becomes a pointer of 486. Three choices make it work:

- **The limit says when offloading pays.** Carrying the output must cost more than the pointer plus the one look at the file that it will probably cause. Here, 4,000 characters of log are 1,446 tokens, about three times the pointer.
- **Head and tail both stay.** A build usually says at the end what went wrong.
- **The pointer tells the agent what to do next:** the name of the file, its length, and "read it, or grep it". A bare "output truncated" only teaches the model that its tools are unreliable.

> **Watch out.** This function counts lines. A database dump that is one endless line comes back whole, and even twice: once as the head and once as the tail. For such outputs, cut by characters.

The name of the file may come from the model, and a name like `../../turn 9.log` tries to leave the scratch directory ([post 14](hrn-014)). `SAFE` turns the slashes into underscores. The check after it catches what still gets through, such as the name `..`.

The move is **lossless** as long as the file stays there. *Where* it runs decides what it costs. The script tries both places:

| The pointer goes in | The next call sends | Identical to the call before |
|---|---|---|
| in the tool wrapper, before the log enters the history | 15,461 tokens | 95% |
| ten turns later, in place of the log | 32,405 tokens | 46% |

Section 7 shows why the last column is money.

<details>
<summary>Show the script's output</summary>

```text
offload: a build log of 2,000 lines, 35,907 tokens, becomes a pointer of 486 tokens
  4,000 characters of this log are 1,446 tokens
  the model-supplied name '../../turn 9.log' is written inside the scratch directory as .._.._turn_9.log
  at the tool boundary, the next call sends 15,461 tokens, not 52,849, and shares 14,752 of 15,461 tokens (95%) with the call before
  swapped in ten turns later instead, that call shares 14,917 of 32,405 tokens (46%) with the call before
```

</details>

---

## 4. Clear: retire spent tool results (nearly lossless)

Now the tins. The agent reads a file, thinks about it, makes an edit and moves on. What it decided still matters. The lines that it read do not, and they travel along on every later call.

So once a result has been used, we replace it with a stub: `[cleared: read_file, 52 lines; re-run the call if needed]`. The agent keeps its own reasoning, and the file is one call away. [Compress strategies](ctx-012) in *Context Engineering* looks at what this saves in one request. Here we need a policy for a running loop.

### A policy you can copy

Anthropic offers this move on the server as [context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing), still in beta on 23 December 2026. Your harness keeps the full history, and the provider replaces the oldest results with a placeholder before the model reads the prompt. The settings are a good checklist even if you write your own version:

| Setting | Default | What it decides |
|---|---|---|
| `trigger` | 100,000 input tokens | when clearing starts, in tokens or in tool uses |
| `keep` | 3 tool uses | the newest results stay, because the agent may still be working with them |
| `clear_at_least` | none | if less than this can be freed, nothing is cleared |
| `exclude_tools` | none | tools whose results are never cleared |
| `clear_tool_inputs` | `false` | the calls stay visible, and only the results go |

<details>
<summary>Show a request that turns it on</summary>

The request needs the beta header `context-management-2025-06-27`.

```json
{"context_management": {"edits": [{
  "type": "clear_tool_uses_20250919",
  "trigger": {"type": "input_tokens", "value": 60000},
  "keep": {"type": "tool_uses", "value": 5},
  "clear_at_least": {"type": "input_tokens", "value": 10000},
  "exclude_tools": ["create_ticket", "charge_card"]
}]}}
```

The response reports `cleared_tool_uses` and `cleared_input_tokens` under `context_management.applied_edits`. That is the signal "edits applied" of Section 2.

</details>

Does it help? Anthropic's [announcement](https://claude.com/blog/context-management) (29 September 2025) says that on an internal evaluation for agentic search "Context editing alone delivered a 29% improvement", and 39% together with a memory tool. In a web search test of 100 turns it cut token use by 84%. These numbers are *reported*: we cannot check the tasks or the baseline.

An independent study is *controlled*. Lindenbauer and colleagues ([arXiv 2508.21433](https://arxiv.org/abs/2508.21433), 2025) ran a coding agent on SWE-bench Verified, a benchmark of real software issues, with five model setups. Hiding old tool results cut the cost by about half in four of them, and it matched the solve rate of summaries written by a model. But look at one of the five, Gemini 2.5 Flash with thinking. It solved 40.4% of the tasks with its full history, 36.4% with old results hidden, and 31.4% with summaries. A lighter window is not always a better one.

Hiding first and summarising only as a last resort, which is also the order of our ladder, was another 7% cheaper than hiding alone (one model, 50 tasks). It needed tuning, though: the number of results to keep that suited one agent made another one far worse.

### What must never become a stub

A stub makes a promise: "re-run the call if needed". That promise has to be true.

- **Safe to clear:** results that are deterministic and cheap to get again, such as a file read, a search, a directory listing or a test run. After an edit you get the present state and not the old one, which is usually what you want.
- **Not safe:** a live reading, a call that you pay for, and anything with a side effect.

Ask for a production latency again, and you get a different number. The agent then compares the two as if they were one reading. Repeat a call that opened a ticket, and you have two tickets.

Such results are left out of the clearing and carried in a summary. This is the one place where the cheaper rung is the wrong one. In our run, `query_metrics` (live) and `create_ticket` (a side effect) are excluded, and Section 5 has to take care of them.

> **Watch out.** `exclude_tools` is enforced by code. A line in the system prompt that says "never repeat a payment" is only a request. Keep the result, and you do not depend on the model's good behaviour.

---

## 5. Compact: summarise the older turns (lossy)

The tins are gone, and the rucksack is still heavy. What is left is the guidebook: dozens of ordinary turns, with the agent's own reasoning. **Compaction** replaces the older turns with a short **brief**, usually written by a model.

A brief is smaller *because* it leaves things out. So decide beforehand what must survive. We call that decision the **information-loss budget**.

> **Find the mistake.** A run began with this goal: "Fix the failing parser test without changing the public API, and keep p95 parse latency under 40 ms in production." (P95 latency is the time that 95% of the requests stay below.) After a compaction the brief says: "Goal: fix the parser test and keep latency low. Most of the work is done." What will go wrong?

<details>
<summary>Show the mistake</summary>

**Two limits are gone.** Nothing forbids a change to the public API any more, and "low" is not 40 ms. The agent will not notice, because this brief is now all it knows about the beginning. "Most of the work" does not help either: which files, and which tests pass? The brief reads well, and that is what makes it dangerous.

</details>

### Write the contract down

The budget is the text of the summary prompt. A list of named fields is easier to check than free prose:

```text
Summarise the run so far for the agent that will continue it.
Preserve, in this order:
1. The goal, verbatim, and every constraint the operator set.
2. Decisions taken, each with the reason given for it.
3. Files touched, by absolute path, and the current branch or diff.
4. Which checks were last seen passing, and which are failing.
5. Open questions, and the next concrete action.
Drop: verbatim tool output, superseded attempts, recap, politeness.
Bullet points, under {target_tokens} tokens.
```

Fields 3 and 4 belong to a *run*. Without them, the agent reads files again that it has edited itself and repeats tests that were green. Add the results that you could not clear, such as the ticket number. And remember that this is a request to a model. Code can check that a ticket number is still in the brief. It cannot easily check that the right reasons are.

### Cut without breaking the request

Where do the old turns end? The obvious code keeps the last few messages: `messages[-keep_last:]`. In an agent's history that is a trap. Each tool call is an assistant message, and its result is the user message after it. Cut between the two, and the request contains a result that nobody asked for. Anthropic's interface rejects it with an error 400, and the message does not mention your compactor.

![Turns 37 to 40 of the generated run as a row of message cards, each assistant turn a blue tool call and each user turn its green result. A red line shows the cut by count, the last five messages, starting on the result tu_38 whose call is cut away; a purple line one message earlier is the safe cut. Below, the compacted request of 7 messages: one user brief, then turn 38's call and result onward.](diagrams/02-safe-cut.svg)

*The red cut keeps the result of call 38 and folds away the call. One message earlier, the cut is clean.*

The repair is a small loop. It walks the cut back until every call in the old part has its result and the kept part starts with an assistant message. The brief goes in front as a user message, so the roles still alternate. This is [`compact.py`](codebox):

```python
def open_tool_uses(msgs):
    """Ids of tool_use blocks in msgs whose tool_result is not also in msgs."""
    used, answered = set(), set()
    for m in msgs:
        for b in m["content"] if isinstance(m["content"], list) else []:
            if b.get("type") == "tool_use":
                used.add(b["id"])
            elif b.get("type") == "tool_result":
                answered.add(b["tool_use_id"])
    return used - answered


def compact(messages, summarise, *, keep_last=6):
    """Fold the head into one brief, cutting only where no tool call is left open."""
    cut = max(1, len(messages) - keep_last)
    while cut > 1 and (open_tool_uses(messages[:cut])
                       or messages[cut]["role"] != "assistant"):
        cut -= 1
    head, tail = messages[:cut], messages[cut:]
    if len(head) < 2:
        return messages                       # nothing worth folding yet
    brief = {"role": "user", "content": [
        {"type": "text", "text": "[brief of earlier turns]\n" + summarise(head)}]}
    return [brief] + tail                     # user, then the assistant turn the tail starts with
```

The system prompt is not in this list, so the compactor cannot fold away your rules. After 40 turns of our run, the request falls from 139,570 tokens to 4,869, with a brief of 467.

What did that cost in knowledge? Our `summarise` is a simple stand-in for a model. It keeps the goal, the files, the last check, the ticket and the highest value of each live reading. Of the 37 decisions that it folds, the brief names six. The others are gone, and nothing in it says so. That is what *lossy* means.

<details>
<summary>Show the start of the script's output</summary>

```text
naive cut, messages[-5:]: starts with a user turn; orphaned tool_result: ['tu_38']
compact(keep_last=5): 81 -> 7 messages; the kept tail starts with an assistant turn; open tool calls: []
compact(keep_last=6): 81 -> 7 messages; the kept tail starts with an assistant turn; open tool calls: []
request: 139,570 -> 4,869 tokens; the brief: 467 tokens
first call after it: 773 of 4,869 tokens are a byte-identical prefix (16%, tools and system prompt); the call after that: 4,869 of 8,169 (60%)
```

</details>

> **Watch out.** On Anthropic's newest models, among them Claude Opus 5.6 and Sonnet 5.6, the model's thinking blocks are tied to everything before them. If your own code clears or summarises earlier turns, the thinking in the turns you keep [fails a check](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks), and the request can end in an error 400. Take those blocks out of the kept turns, or let the provider make the change.

### Or let the provider do it

Anthropic's [compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) runs on the server, in two kinds, both in beta. *On demand*, you ask for a summary and put the returned block first in `messages`. *At a token threshold*, the provider summarises by itself, at 150,000 input tokens unless you change that. Its documentation recommends the first kind wherever it is available.

It also calls compaction the primary strategy for most long conversations, and clearing a tool for special cases. That is not our order. Ours goes by what is lost, and theirs saves you the summary prompt and most of this code.

<details>
<summary>Show the names you need for a request</summary>

On demand: the beta header `compact-2026-09-04`. At a threshold: the edit type `compact_20260112` with the beta header `compact-2026-01-12`.

</details>

Products do it too. Claude Code [compacts automatically](https://code.claude.com/docs/en/model-config#default-auto-compact-thresholds), on current models with a million-token window by default near 400,000 tokens. OpenAI's Codex has a [limit you can set](https://developers.openai.com/codex/config-reference), `model_auto_compact_token_limit`. OpenAI's [server-side compaction](https://developers.openai.com/api/docs/guides/compaction) returns an encrypted item that people are not meant to read, so you cannot look up what it dropped.

### When to fire

We use the two triggers of [compress strategies](ctx-012) in *Context Engineering*, both a share of a token **budget** that you choose. They are a starting point and not a measured law:

- **Soft trigger, 80%:** the cheap moves run.
- **Hard trigger, 95%:** the older turns are summarised.

The gap keeps the lossy move from being the first thing that happens in a busy window. In the figure at the top, clearing at calls 97 and 123 postpones the only compaction to call 138.

> **Watch out.** Leave room for the summary itself. At 95% of a 200,000-token window, 10,000 tokens remain for the instruction and the brief. Set the hard trigger too high, and the run dies of the call that was meant to save it.

Trigger on fill and not on a number of turns. Twenty short turns and five turns with build logs are not the same window. Anthropic's settings are never a share of the window. They count tokens or tool uses, which is easier when one policy serves several models.

---

## 6. Reset: wipe the window behind a handoff (total)

Sometimes no sorting helps, and you leave the rucksack at the hut. In a **reset**, the agent writes a handoff file, the harness throws the window away, and a fresh window starts from the file.

Why go so far? Anthropic's Justin Young wrote about long-running agents that ["compaction isn't sufficient"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (26 November 2025): it "doesn't always pass perfectly clear instructions to the next agent". His colleague Prithvi Rajasekaran [describes the reset](https://www.anthropic.com/engineering/harness-design-long-running-apps) (24 March 2026) as "clearing the context window entirely and starting a fresh agent, combined with a structured handoff that carries the previous agent's state and the next steps". Compaction "doesn't give the agent a clean slate", so context anxiety can persist.

The same article holds the best argument against resets. They add coordination, tokens and waiting. When Claude Opus 4.5 largely stopped showing context anxiety, Rajasekaran dropped them and ran one continuous session with automatic compaction. So check whether *your* model needs a reset before you build one.

[Post 08](hrn-008) builds the handoff file, with the spec, what is done, what is next, and the state of the files. For a reset, add two fields:

- **Decisions, each with its reason,** so that the next window does not discuss them again.
- **Open questions,** including whatever the run was waiting for.

Among the state, list the scratch files that offloading has written. A pointer to a file that nobody mentions is lost with the window.

> **Tip.** Test the handoff before you need it. Give a fresh window this file and nothing else, and ask for the next concrete action. If it has to ask you something, a field is missing.

In a trace, a poor handoff shows up as repeated work at the start of each window: the new session settles again what the last one had already settled. A reset done over and over against a written spec is the **Ralph loop** of [post 18](hrn-018). [An animated version](diagrams/05-context-reset.svg) of the figure shows a window that fills, clears in one frame, and leaves the handoff file standing.

---

## 7. What each move costs the prompt cache

So far we have counted tokens. The bill counts something else.

A **prompt cache** stores the front of a request and charges much less for reading it again, as long as it is exactly the same ([post 03](hrn-003)). The order is tools, then system prompt, then messages. A **breakpoint** is the mark that says "store up to here", and what it stores is an **entry**. If a block changes, an entry that ends before it stays valid, and everything from the change on has to be stored again ([Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), Claude Platform documentation). An entry lives for five minutes by default, and each use renews it.

As long as the loop only adds to the end, nearly everything is read cheaply. Clearing, compacting and resetting all change what has already been stored.

It is not a total loss. Put a breakpoint at the end of the system prompt, and after a compaction "The system prompt cache remains valid and is read from cache", says Anthropic's [page](https://platform.claude.com/docs/en/build-with-claude/compaction-threshold). What has to be stored again is the message history, from the first change on.

### The arithmetic

Take a session of 160,000 tokens and a brief of 5,000, both illustrative. We use Claude Sonnet 4.6, as in post 03 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked on 23 December 2026). Measured against normal input at 3 dollars per million tokens, output costs 5 times as much, writing to the cache 1.25 times, and reading from it 0.1 times. A **token-equivalent** is the price of one normal input token.

A **deep** compaction shrinks the session to 25,000 tokens. A **shallow** one stops at 130,000.

> **Predict first.** The shallow compaction removes 30,000 tokens, and the deep one 135,000. Both write a brief of 5,000. What does the shallow one cost, compared with the deep one?
>
> - **A.** About a quarter, because it removes about a quarter as much.
> - **B.** About the same, because the brief is equally long.
> - **C.** More than three times as much.

<details>
<summary>Check your prediction</summary>

**C.** You pay for what *stays*. After either compaction, the shorter history has to be stored in the cache again, at 1.25 times the normal price. That is 130,000 tokens for the shallow one and 25,000 for the deep one.

</details>

One compaction has two costs. The summary call reads the old session from the cache and writes the brief. The next call then stores the new, shorter prefix, where it would otherwise have read the old one. For the deep compaction:

$$0.1 \times 160{,}000 + 5 \times 5{,}000 + (1.25 \times 25{,}000 - 0.1 \times 160{,}000) = 56{,}250$$

After that, each call reads 135,000 tokens fewer, which saves $0.1 \times 135{,}000 = 13{,}500$. [`cache_cost.py`](codebox) does this for both:

| In token-equivalents | Deep, to 25,000 | Shallow, to 130,000 |
|---|---|---|
| Summary call: read the session, write the brief | 41,000 | 41,000 |
| First call after: store the new prefix, less the read it replaces | 15,250 | 146,500 |
| **The compaction** | **56,250** | **187,500** |
| Saved on every later call | 13,500 | 3,000 |
| Later calls until it has paid for itself | 4.2 | 62.5 |

![A line chart of the net cost of a compaction, in token-equivalents, against the number of later calls, for two dashed illustrative lines. The deep compaction starts at 56,250 and crosses zero after 4.2 calls; the shallow one starts at 187,500 and crosses zero after 62.5 calls.](diagrams/03-break-even.svg)

*The line falls by the saving of each later call. Below zero, the compaction has earned its price.*

So **compact rarely and deeply**. Going from 160,000 to 25,000 in ten small steps costs 23.5 times as much as in one, if we count only the compactions themselves.

> **Tip.** Send the summary request while the cache is still warm, as the same conversation with "summarise the above" at the end. If you paste the old turns into a new request instead, you pay full price for them. The deep compaction then costs 180,250 and needs 13.4 calls.

<details>
<summary>Show the script's output</summary>

```text
multipliers: output 5x, cache write 1.25x, cache read 0.1x of base input
line item                                                 deep   shallow
session after the compaction (tokens)                   25,000   130,000
summary call: cached prefix read warm at 0.1x           16,000    16,000
summary call: 5,000 output tokens at 5x                 25,000    25,000
first call after: write at 1.25x less read at 0.1x      15,250   146,500
the compaction event                                    56,250   187,500
saved on every later call                               13,500     3,000
calls to break even                                        4.2      62.5
deep, summary call sent cold at 1x: event 180,250, break even after 13.4 calls
deep event in dollars: $0.17; saved per later call: $0.0405
ten shallow compactions to the same 25,000: 1,321,875, 23.5 times one deep one
```

</details>

### How far these numbers reach

**Both waiting times depend on a read price of 0.1.** On Claude Opus 5.6 and Sonnet 5.6 a cache read costs only 0.05 times the input price, and on a few models still less. The compaction costs the same number of token-equivalents, and each later call saves half as much. At 0.05, the compactions pay for themselves after 8.3 calls and 125. The cheaper the reads, the less a compaction earns.

**Money is not the only reason.** You also compact to get room and a cleaner window, and this script puts no price on either.

**The cost script is strict in one place and kind in another.** It stores the whole new prefix again, although the tools and the system prompt could keep an entry of their own, so a real bill can be a little lower. It also assumes that the old session is still in the cache, and that nothing new is added to the history.

**The percentages in this post are upper limits.** Our other scripts count how much of a request is byte for byte the same as the call just before it. A provider may find less, because it stores an entry only where a breakpoint stands, and looks back at most 20 positions for one. It also has a minimum: the 773 tokens of tools and system prompt in our toy are too few for Sonnet 4.6, which caches nothing under 1,024.

### Clearing has a bill too

The oldest results stand near the front. When [`offload.py`](codebox) clears after turn 40, it frees 87,795 tokens, and only 4,465 of the remaining 51,775 are still the same as before. Without the clear, it would be 99%.

> **Find the mistake.** "Then I clear a little on every turn," says a colleague. "As soon as a result is three calls old, it becomes a stub. The window stays small, no model is called, and so it is free." The harness has one cache breakpoint, at the end of each request. What does the colleague overlook?

<details>
<summary>Show the mistake</summary>

**Each stub breaks the entry that was just stored.** The cache entry of the last call ends at its last message, and it contains the full result. Now that result is a stub, so the entry no longer matches, and neither does any earlier one that held a result in full. Such a call may find next to nothing in the cache, and writes the whole request again at 1.25 times the price. The window looks lean, and the bill can still rise. In a trace you see it as cache reads that stay near zero.

It is not a law. The study in Section 4 hid one more result on every turn and still halved its cost, at its own prices. So compare the two sums for your run: the tokens you no longer read, and the tokens you store again.

The safe habit is to clear rarely and a lot at a time. This is the purpose of `clear_at_least`: "clear enough tokens to make the cache invalidation worthwhile", says the documentation.

</details>

[Post 23](hrn-023) adds up what a stable prefix saves over a whole run.

---

## 8. Prevention: keeping bytes out of the prefix

The lightest souvenir is the one you never pack.

Clearing, compacting and resetting are **corrective**. They change a history that has already been sent and stored. **Preventative** moves act earlier, so they leave the stored prefix alone and make the corrective moves rarer. We have two:

- **Offloading at the tool boundary,** inside the tool wrapper. The log never enters the history. If the same function runs ten turns later, it is a clear, with the bill of a clear: 46% instead of 95% in Section 3.
- **Progressive disclosure** ([post 07](hrn-007)), which loads the description of a tool only when a task needs it, whether the tool is your own or comes over the Model Context Protocol (MCP).

The second one has a condition: *append* a new description, and never swap it into the tool block. That block stands at the very front, so a change there loses the stored version of everything behind it. Anthropic has a beta for appending, `inline-tools-2026-09-15`. It sends the new definition in a message and leaves the tool list as it was.

---

## 9. Choosing between them

Now we can put the ladder together. Take the lowest rung that solves your problem:

![Four cards stepping up. Offload, lossless, loses nothing and leaves the cache untouched at the tool boundary; clear, nearly lossless, loses the raw bytes and breaks the cache from the first cleared result; compact, lossy, loses what the brief drops and rewrites the cache after the system prompt; reset, total, loses all the handoff lacks and also rewrites the cache after the system prompt.](diagrams/04-ladder.svg)

*The cards are ordered by what is lost. Only the first leaves the stored prefix whole.*

| What you see | What to do |
|---|---|
| One huge output | Offload it, in the tool wrapper. |
| Many old results that can be fetched again | Clear them, in one batch. |
| Results that cannot be fetched again | Skip a rung: keep them, and carry them in a summary. |
| Many ordinary turns | Compact the old part deeply, and keep the newest turns word for word. |
| A job for several windows, or a window that a summary cannot save | Reset, behind a tested handoff. |

Two rules stand above the table. **Prefer prevention.** And **measure**: run the agent with and without the lossy moves ([post 22](hrn-022)). A brief that has lost an important fact does not look wrong. You find out only if you look for it.

---

## 10. Make it run

Five scripts in the [code panel](codebox) share one generated run, [`transcript.py`](codebox). They count tokens with `tiktoken`, OpenAI's tokeniser, as a stand-in for the provider's own, and all sizes are illustrative. [`ladder.py`](codebox) puts the moves together and prints the numbers behind the figure at the top.

<details>
<summary>Show the output of ladder.py</summary>

The soft trigger clears only if that frees at least 10,000 tokens. The last column says how much of the rewritten request is the same as the call before.

```text
window 200,000 (illustrative); soft trigger 160,000; hard trigger 190,000; calls 2 to 141
unmanaged: call 54 would send 201,343 tokens, past the window
managed: build logs offloaded at the tool boundary before calls 10, 31, 52, 73, 94, 115
call  rung       before    after  shared with the call before
  97  clear     160,617  126,229  4,465 of 126,229 (4%)
 123  clear     172,367  161,705  122,790 of 161,705 (76%)
 138  compact   190,428    8,447  773 of 8,447 (9%)
managed peak: 186,870 tokens; last call: 12,147
```

</details>

## Case file: ninety blends

This laboratory is invented, and so are its numbers. The prices and rules are those of this post.

You look after the agent of a perfume house. A hotel chain wants a scent that smells of rain on warm stone, at a fixed price, and the agent tests ninety blends in one long run. For each blend it asks for three things at once: `read_recipe` and `read_table` open files on the laboratory's disk, and `panel_vote` lets four people smell a paper strip and give marks. The strips change as they dry, and noses get tired.

At blend 61 the soft trigger fires. Tool results are 71% of the input.

> **Case question 1.** What do you clear?
>
> - **A.** The old recipes and tables, in one batch. The votes stay.
> - **B.** The oldest results of all three tools, except the three newest.
> - **C.** Nothing. A model should summarise all of it.

<details>
<summary>Check your answer</summary>

**A.** Recipes and tables lie on the disk, so a stub tells the truth. A vote cannot be repeated: the strip has dried, and the four people would be smelling something else. Plan B would delete those votes and tell the agent to "re-run the call". Plan C pays a model to retell files that you can open again.

</details>

At blend 78 most of the weight is the agent's own reasoning, so it is time to compact. A colleague has written a program that keeps the last eight messages word for word and puts a brief in front. It passed all its tests, in which it always ran between two blends. Today it starts just after the agent has asked for the three things of blend 79, and before the results are back.

> **Case question 2.** What does the next request look like?
>
> - **A.** It is valid, because eight is an even number and every blend takes two messages.
> - **B.** It is valid, but blend 79 is missing from it.
> - **C.** It is rejected, because the kept part begins with results whose calls are in the brief.

<details>
<summary>Check your answer</summary>

**C.** Count back from the end: the open call of blend 79, then results and calls in turn. The eighth message from the end holds the *results* of blend 75, and the calls for them have been folded away. An even number works only while the last message is a result. A cut that walks back to the next assistant message works in both cases.

</details>

With the cut repaired, you let blend 79 finish. No call is open. The session holds 160,000 tokens, a compaction would bring it to 25,000, and the four testers leave for a lunch of 45 minutes. Cache entries live for five.

> **Case question 3.** When do you compact?
>
> - **A.** After lunch, when the agent needs the room.
> - **B.** Now, before the testers have found their coats.
> - **C.** During lunch, in ten small steps.

<details>
<summary>Check your answer</summary>

**B.** Now the summary call reads 160,000 tokens at a tenth of the price. After lunch the cache is empty, and the same reading costs 144,000 token-equivalents more. The first call after lunch has to store its history again in any case, and 25,000 tokens are cheaper to store than 160,000. Plan C is the ten shallow compactions of Section 7.

</details>

<details>
<summary>Close the case</summary>

You compact before lunch. The brief holds the customer's words, the price limit, the reasons for each rejected family of blends, and the votes. Before you go to eat, a line of code counts them: 79 blends, 79 sets of marks. After lunch the agent tests the last eleven, and the hotel chain gets its three samples.

For the next customer you change one thing. The tables go to disk inside the tool wrapper and never enter the history. That run may still need a compaction. It will not need one because of tables.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Letting a huge output into the history, and paying to take it out later.
2. Clearing a result that cannot be fetched again.
3. Accepting a brief that reads well and has lost a limit, a file or a failing check.
4. Cutting the history by a count of messages.
5. Compacting or clearing a little and often, or with no room left for the summary.
6. Resetting behind a handoff that nobody has tested.

---

## Further reading

- Hong, Troynikov and Huber, ["Context Rot: How Increasing Input Tokens Impacts LLM Performance"](https://www.trychroma.com/research/context-rot) (Chroma, 14 July 2025): 18 models on inputs of growing length.
- Lindenbauer et al., ["The Complexity Trap"](https://arxiv.org/abs/2508.21433) (2025): hiding old tool results against summaries written by a model.
- Anthropic, ["Context editing"](https://platform.claude.com/docs/en/build-with-claude/context-editing) and ["Compaction"](https://platform.claude.com/docs/en/build-with-claude/compaction) (Claude Platform documentation), and ["Managing context on the Claude Developer Platform"](https://claude.com/blog/context-management) (29 September 2025): the settings, and the reported gains.
- Anthropic, ["Prompt caching"](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and ["Pricing"](https://platform.claude.com/docs/en/about-claude/pricing) (Claude Platform documentation): what a cache matches, and what it costs.
- Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 26 November 2025), and Prithvi Rajasekaran, ["Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps) (Anthropic, 24 March 2026): the case for resets, and then the case for dropping them.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): compaction, offloading and full resets.
- ai-boost, ["awesome-harness-engineering"](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a reading list with a section on context delivery and compaction.
- [How LLMs read context](ctx-003), [context failure modes](ctx-006) and [compress strategies](ctx-012) in *Context Engineering*: the same problem in a single request.

## What to read next

- **[Post 10 - Continual learning and the ratchet: every mistake becomes a rule](hrn-010):** what an agent should remember when the task is over.
- **[Post 18 - Long-horizon and multi-context execution: Ralph loops and context bridging](hrn-018):** the reset as a way of working, one fresh window after another.
