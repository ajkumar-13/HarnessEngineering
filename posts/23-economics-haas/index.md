# 23 - The economics of a harness and Harness-as-a-Service

> **TL;DR.** An agent pays for its whole history again at every step, so the bill grows much faster than the run. In this post we take one run apart until every cent has a reason, and then look for what makes it cheaper: a cache that moves along, a ceiling that fits the task, a smaller model, a rented harness. One of these can make the bill rise. And at the end, the largest item is one that no token price list mentions.

![Computed cumulative dollars against loop iterations 1 to 40 for one illustrative run at Claude Sonnet 4.6 rates: uncached curves up to 0.94 dollars at 12 iterations and 8.33 at 40, a cached static head runs just below, and a rolling breakpoint rises almost straight, 0.33 and 1.60.](diagrams/01-loop-cost.svg)

*The same run, paid for in three ways. Without a cache, the bill bends upwards.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Without a cache, input grows with the square of the turns.** Twelve turns of our example cost 0.94 dollars, and forty cost 8.33.
- **Cache the conversation, not only its head.** On Claude Sonnet 4.6, a cached head saves 15% of the twelve-turn run, and a breakpoint that moves with the conversation saves 65%.
- **What the task is worth gives you an upper limit for the ceiling.** What a run normally costs tells you when something is wrong.
- **A cheaper model can make a run dearer,** because it starts without a cache. Do the sum with today's prices: with Haiku 4.5 it goes one way, and with Haiku 5.5 the other.
- **Count per success, and count the people.** In our example the tokens are 0.55 dollars and the review is 9.
- **A rented harness adds a second meter to the token bill.** Ask what that meter does while nobody works.
- **Volume seldom decides between building and renting.** Control and the cost of leaving do.

**Have ten minutes?** Read [Section 4](#4-prompt-caching-across-loop-iterations) for the cache, [Section 7](#7-cost-per-run-is-the-wrong-number) for the number that counts, and [Section 8](#8-harness-as-a-service) for the rented harness.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the agent loop, its four exits and the token arithmetic of one run.
>
> **Safe to skip?** You can skip this post if you can already price a run with and without a rolling cache breakpoint, derive a budget ceiling from what the run is worth, and compute the cost per successful run and the point where building beats renting.
>
> **After reading, you will be able to:**
>
> - Price one agent run from its iteration count and growing context three ways: uncached, with a cached static head, and with a rolling cache breakpoint.
> - Explain why an uncached run's input bill grows with the square of its iterations, and what breaks a rolling breakpoint mid-run.
> - Set a latency budget by who is waiting and a budget ceiling from what a run is worth, enforced before the call that would cross it.
> - Compute cost per successful run and cost per unit shipped, and rank two harnesses by them rather than by cost per run.
> - Compare a model API, an SDK the team hosts and a hosted agent runtime by what each bills for, and work a build-versus-rent crossover.

---

## 1. The question: what does a loop cost?

It is raining, and you are sitting in a taxi. The light is red, the wheels stand still, and the meter runs on. That is annoying, and it is fair, because the driver is waiting as well.

Now imagine a stranger taxi. At every corner it charges you for the whole way so far, and at the next corner it does so again. The first corner costs next to nothing. By the twelfth, you have paid for the first street twelve times.

An agent without a cache is this second taxi. The model remembers nothing between calls, so each call sends the whole history again ([post 03](hrn-003)). The first request of our running example has 6,000 tokens. Each turn adds about 600 tokens of output and 2,500 of tool result, so the twelfth request has 40,100. These sizes are illustrative. The input bill is the number of requests times the *average* request, and the average grows with the number. So it grows with **the square of the iteration count**.

*Context Engineering* has priced a single call ([the economics of context](ctx-005)). Here we price the whole ride.

> **Predict first.** At turn 3 of 12, the model writes an explanation of 600 tokens. On Claude Sonnet 4.6, an output token costs five times as much as an input token. Without a cache, what costs more over the run?
>
> - **A.** Writing it, because output is five times as dear.
> - **B.** Reading it again on the turns that follow.
> - **C.** Both cost about the same.

<details>
<summary>Check your prediction</summary>

**B.** Writing it costs 600 tokens at 15 dollars per million, 0.009 dollars. Then nine later requests carry it along, 5,400 input tokens at 3 dollars per million, 0.0162. An output token is paid once as output, and then as input on every turn until the end.

</details>

Tool results obey the same rule and are larger. A test log of 12,000 tokens that arrives at turn 3 adds 0.32 dollars to a run that otherwise costs 0.94, as [`loop_cost.py`](codebox) works out. That is the economic case for writing a large output to a file and leaving a pointer ([post 08](hrn-008)).

---

## 2. Latency budget for an autonomous run

The second meter in the taxi is the clock. An agent's chain of decisions is serial: the model cannot choose its second action before it has seen the result of the first. At an illustrative two seconds for the model and one for the tool, twelve turns take 36 seconds.

What can you shorten?

- **Tools that do not depend on each other** can run side by side, so you wait only for the slowest ([post 06](hrn-006)).
- **Sub-agents** cut the time to that of the slowest one, and you pay for it in tokens ([post 16](hrn-016)).
- **A cached history** is quicker to process as well. In the twelfth turn, 3,100 of 40,100 tokens are new.
- **Streaming** helps where a person reads the answer. In the middle of a loop it saves time only if a tool can start before the response has ended ([post 03](hrn-003)).

How long a run may take depends on who is waiting. These ranges are illustrative:

| Mode | Who is waiting | Time | Turns that fit | What you can afford |
|---|---|---|---|---|
| **Interactive** | a person at a prompt | seconds to about a minute | about 5 to 15 | one attempt, a quick check, an early question |
| **Background** | a queue | minutes to hours | tens to low hundreds | retries, full verification, a sub-agent or two |
| **Long-horizon** | a schedule | hours to days | thousands, over many contexts | resets and handoffs ([post 18](hrn-018)) |

If your harness serves two of these modes, give each a ceiling of its own. With one for both, either the person waits too long or the night job stops too early.

---

## 3. Budget ceilings as guardrails

[Post 19](hrn-019) showed how to enforce a ceiling: reserve the next request and its longest reply *before* the call, and leave a handoff when you stop. It left one question open. How high should the ceiling be?

Start with what the run is worth. Say a solved task is worth 2.00 dollars, and the harness solves 55% of what it tries. Both numbers are illustrative. Then a run that you *start* is worth $2.00 \times 0.55 = 1.10$ dollars on average, because failed runs are billed too. If a person checks each run, subtract what that costs. If your runs cost more than the rest on average, the agent loses money.

With a ceiling of 1.10 that cannot happen, as long as the 55% are right. But this limit says nothing about whether a run is healthy. If runs normally cost 0.33 dollars, one that has reached 0.90 is probably stuck, and it is still well below the ceiling. Set a second mark near the most expensive runs that *succeeded*, and look at what crosses it.

> **Watch out.** A lower ceiling is not free. Some runs would have succeeded one turn later, and now you pay for all their turns and get nothing. When you lower a ceiling, count the successes that you cut off, and calculate the success rate again.

A ceiling limits what a run can *spend*. A check after every step limits what it can *waste*. In [post 11](hrn-011), an error enters the same running example at turn 2, and nobody looks until the end. Eleven of twelve steps are lost, 92%. They carry 98% of the input tokens, because the late steps are the heavy ones.

---

## 4. Prompt caching across loop iterations

Now the other tariff. A **prompt cache** stores the front of a request and charges much less for reading it again. The rule is short: a change loses what stands *behind* it ([post 09](hrn-009)). Anthropic's order is tools, system prompt, messages, and these are its prices per million tokens ([pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked on 24 December 2026):

| Model | Input | Write, 5 minutes | Write, 1 hour | Read | Output | A write costs as much as |
|---|---|---|---|---|---|---|
| Claude Sonnet 4.6 | 3.00 | 3.75 | 6.00 | 0.30 | 15.00 | 12.5 reads |
| Claude Sonnet 5.6 | 2.00 | 2.50 | 4.00 | 0.10 | 10.00 | 25 reads |
| Claude Opus 5.6 | 4.00 | 5.00 | 8.00 | 0.20 | 20.00 | 25 reads |
| Claude Fable 5.2 | 8.00 | 10.00 | 16.00 | 0.20 | 40.00 | 50 reads |
| Claude Haiku 5.5, up to 100,000 tokens | 0.10 | 0.125 | 0.20 | 0.01 | 0.50 | 12.5 reads |

The multipliers behind it: a write costs 1.25 times the input price, or 2 times for an hour. A read costs 0.1 times on Sonnet 4.6 and the Haiku models, 0.05 on Sonnet 5.6 and Opus 5.6, and 0.025 on Fable 5.2. The last column counts five-minute writes, and it will matter soon. A prefix also has a minimum length, 1,024 tokens on Sonnet 4.6 and 512 on the other four. A shorter one is not cached, and you get no error message.

> **Watch out.** Do not compare models by this table alone. Claude 4.7 and later models cut the same text into roughly 30% more tokens. And above 100,000 tokens, cached ones included, Haiku 5.5 charges five times as much for the whole request.

### The prefix is not only the head

Many people think of the cacheable part as the fixed head: the system prompt and the tool definitions. For single calls that is right. But a loop only *appends*. Nothing before the newest turn changes, so the whole conversation so far is a stable prefix for the next request.

So put a **breakpoint**, the mark that says "store up to here", at the end of the newest turn, and let it move along. With automatic caching the provider does that for you: "the cache point moves forward automatically as conversations grow" ([Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)). You may set up to four, one for each speed of change:

```text
tools      change when you deploy             breakpoint 1
system     prompt and lasting rules           breakpoint 2
context    spec, memory file, examples        breakpoint 3
history    turns 1 to n-1, never edited       read from the cache
turn n     the newest result                  breakpoint 4, moves every turn
```

You still read the history again at every turn, but at a tenth of the price or less.

### What breaks it

**An edit further up.** A tool list in a new order, a time of day in the system prompt, a memory file that changes in the middle of a run: everything behind the change is written again instead of read. On Sonnet 4.6 the same tokens then cost 12.5 times as much, and on Fable 5.2 50 times. The better the discount, the dearer the accident.

On some newer models an edit to anything already sent can even be refused with an error 400, so add new instructions at the end. Compaction rewrites the history on purpose. Do it rarely and thoroughly ([post 09](hrn-009)).

**A very long turn.** From a breakpoint, the provider looks back over 20 blocks of content at most. A turn that adds more misses the stored history, although nobody has edited anything.

**The clock.** An entry lives for five minutes, counted from the start of the last request that used it. A slow test suite or a person at lunch outlasts that. [Post 18](hrn-018) has the rule: choose the lifetime from the longest gap between the starts of two calls. If each entry has expired before the next call, caching makes the input 25% *dearer* than no cache at all.

The hour has its price too. In our run it costs 9 cents more, and one prevented cold start pays that back only from turn 9 on, when the history is long enough. Anthropic's rule of thumb is to take the hour once about one turn in twenty follows a pause of five minutes to an hour. On Fable 5.2, small requests that keep the short cache warm can be cheaper ([cost guide](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence)).

> **Tip.** The answers look the same when the cache is broken, so watch the usage fields in your trace ([post 21](hrn-021)). Across a full day of real traffic, Anthropic found that agent loops read a median of 84% of their input from the cache, and advises you to look for a fault below about 80% ([cost guide](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence)). Our example reaches 85.5%.

---

## 5. One run, priced three ways

Here is the whole run on Claude Sonnet 4.6. With a rolling breakpoint, each request reads what the one before it sent, and writes only what is new:

| Turn | Input tokens sent | Read from cache | Written to cache | Output tokens |
|---|---|---|---|---|
| 1 | 6,000 | 0 | 6,000 | 600 |
| 2 | 9,100 | 6,000 | 3,100 | 600 |
| 6 | 21,500 | 18,400 | 3,100 | 600 |
| 12 | 40,100 | 37,000 | 3,100 | 600 |
| **Whole run** | **276,600** | **236,500** | **40,100** | **7,200** |

- **No cache:** 276,600 input tokens cost 0.830 dollars and 7,200 output tokens 0.108. Together that is **0.938**.
- **A cached head:** 5,000 tokens of tools and system prompt are written once and read eleven times. The other 216,600 input tokens are history, and they still cost the full price. That is **0.793**, 15% less. You have cached the part that does not grow.
- **A rolling breakpoint:** 236,500 tokens read and 40,100 written cost 0.221 dollars. With the same output that makes **0.329**, 65% less.

At forty turns the gap is wider. The run is 3.3 times as long, and without a cache it costs 8.9 times as much, 8.33 dollars. With the rolling breakpoint it costs 4.8 times as much, 1.60 dollars, and 81% is saved.

<details>
<summary>Show the script's output</summary>

```text
12 iterations: last request 40,100 tokens; input 276,600, of which 236,500 already sent the turn before; output 7,200
  uncached     $0.938
  static head  $0.793
  rolling      $0.329
40 iterations: last request 126,900 tokens; input 2,658,000, of which 2,531,100 already sent the turn before; output 24,000
  uncached     $8.334
  static head  $7.811
  rolling      $1.595
growth from 12 to 40 iterations: uncached 8.9x, rolling 4.8x, uncached per iteration 2.7x
saved by the rolling breakpoint: 65% at 12 iterations, 81% at 40; by the static head: 15% at 12
input side only at 12 iterations: rolling $0.221, uncached $0.830
```

</details>

> **Predict first.** With the rolling breakpoint, the run costs 33 cents. It reads 236,500 tokens at 0.1 times the input price, writes 40,100 at 1.25 times, and produces 7,200 output tokens at 5 times. Which is the largest part of the bill?
>
> - **A.** Storing what is new
> - **B.** Reading the history again
> - **C.** The output

<details>
<summary>Check your prediction</summary>

**A.** Turn everything into normal input tokens. The writes count as 50,125, the output as 36,000, and all that reading as only 23,650. The largest number of tokens has become the smallest part of the bill.

</details>

[`price_by_model.py`](codebox) takes those 33 cents apart, for the same token counts at four price lists:

```text
model         no cache   cached  = reads + writes + output   saved
Sonnet 4.6       0.938    0.329  = 0.071 + 0.150  + 0.108       65%
Sonnet 5.6       0.625    0.196  = 0.024 + 0.100  + 0.072       69%
Opus 5.6         1.250    0.392  = 0.047 + 0.201  + 0.144       69%
Fable 5.2        2.501    0.736  = 0.047 + 0.401  + 0.288       71%
```

The order is the same on all four models. At twelve turns, most of the money goes into what is new. In much longer runs, reading catches up. So with a good cache, the next saving is a shorter tool result or a shorter answer.

> **Good to know.** Real runs vary. Anthropic priced recorded runs with and without the cache: without it, SWE-bench Pro tasks cost 3.3 times as much on Opus 5.5, and short sessions on Haiku 5.5 only 1.7 times ([cost guide](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence)). The vendor measured its own product here. Our example comes to 2.8.

---

## 6. Where the money goes, and the levers that move it

The four moves of [post 09](hrn-009) get a column for money:

| Move | The re-read bill | The cache | When it pays |
|---|---|---|---|
| **Offload** to a file | the bytes never enter | untouched | whenever an output is large |
| **Clear** old tool results | stops from here on | lost behind the first cleared result | when much can go at once |
| **Compact** old turns | stops, and costs a model call | the surviving history is written again | rarely and thoroughly |
| **Reset** with a handoff | starts at zero | a full write in the new window | when the task outgrows one window |

Offloading is the only one that costs the cache nothing. The test log from Section 1 adds 0.32 dollars without a cache, and still 0.07 with one. The pointer costs next to nothing.

### A cheaper model for the easy turns

> **Predict first.** On turns 4, 6, 8 and 10, the agent only decides whether to go on. You send these four to Claude Haiku 4.5, which costs a third of Sonnet 4.6, and leave the others where they are. Haiku gets the history uncached. What happens to the bill of 0.329 dollars?
>
> - **A.** It falls by about a fifth.
> - **B.** It falls a little, by 2 or 3%.
> - **C.** It rises.

<details>
<summary>Check your prediction</summary>

**C.** To 0.374, 14% more. A cache belongs to one model, so Haiku has to read 98,400 tokens at its full price of 1 dollar per million. Sonnet would have read most of them from its cache for 0.30. The discount for the small model is a factor of 3, and the one for the cache is a factor of 10.

</details>

That would make a neat rule: never move single turns out of a warm conversation. But prices change. Haiku 5.5 costs 0.10 dollars per million input tokens, the same as a cache read on Sonnet 5.6. With this pair, the bill *falls* by 12%, or by 14% if Haiku keeps a cache of its own:

```text
four turns moved          all on one   small uncached   small with its own cache
Sonnet 4.6 + Haiku 4.5         0.329   0.374 (+14%)     0.325 (-1%)
Sonnet 5.6 + Haiku 5.5         0.196   0.173 (-12%)     0.168 (-14%)
```

So keep the sum, not the rule. And this one leaves out the most important part, namely whether the small model decides correctly. One wrong "we are done" costs more than the 2 cents.

It is often simpler to divide by *role*. A planner, a generator and an evaluator are separate conversations anyway ([post 12](hrn-012)), so each can have its own model and keep its own cache.

Several agents side by side get no discount. They save time rather than money, and if their branches conflict, you pay for some of the work twice ([post 17](hrn-017)).

---

## 7. Cost per run is the wrong number

A run that fails costs the full price and delivers nothing. So divide what you spent by what *succeeded*. [`run_meter.py`](codebox) meters ten illustrative runs, seven of them successful. The three failures ran into the cap of twelve turns, which makes them the dearest of all:

```text
ten runs, 7 passed: spend $2.567, $0.2567 per run, $0.3667 per successful run; a successful run alone averages $0.2256
```

A successful run costs 23 cents, and a *success* costs 37, because it carries its share of the failures.

Two more things belong in the sum: the person who checks the result, and the errors that slip past that person. Faros AI's guide counts both, as [first-pass success and defect escape](https://www.faros.ai/blog/harness-engineering) (22 May 2026, updated 21 December), and [post 22](hrn-022) builds a funnel from them:

```text
cost_per_accepted = cost_per_run / first_pass_success_rate
cost_per_shipped  = (cost_per_accepted + review_cost) / (1 - defect_escape_rate)
```

Now compare two harnesses. B runs a check after every step ([post 11](hrn-011)) and therefore needs more turns. All inputs are illustrative, and a reviewer costs 90 dollars an hour:

| | A: no check | B: a check after every step |
|---|---|---|
| Turns per run | 12 | 16 |
| First-pass success | 48% | 84% |
| Review per accepted result, rejected ones included | 18 minutes | 6 minutes |
| Defects that escape | 14% | 4% |

> **Predict first.** One run of B costs 41% more than one run of A. What does one *shipped* result of B cost, compared with A?
>
> - **A.** About a third as much
> - **B.** About the same, because the higher success rate cancels the extra turns
> - **C.** About 40% more

<details>
<summary>Check your prediction</summary>

**A.** The tokens alone would put B only a little ahead: 0.55 dollars per accepted result against 0.69. But each result also needs a person, and that costs 9 dollars with B and 27 with A.

</details>

```text
harness                   per run  per accepted   review  per shipped
A, no gate                 $0.329        $0.686   $27.00       $32.19
B, gate on every step      $0.466        $0.554    $9.00        $9.95
B costs 41% more per run and 0.31 times as much per unit shipped
```

![Computed stacked bars of dollars per unit shipped for two illustrative harnesses: A, no gate, 0.8 dollars of model tokens and 31.4 of review; B, a gate on every step, 0.6 and 9.4. The token segment is a sliver of each bar.](diagrams/04-cost-per-shipped.svg)

*What one shipped result costs. The thin blue slice is everything that Sections 4 to 6 were about.*

Caching, routing and offloading all work on the thin slice. Whatever saves review time works on the thick one. That result hangs on our assumptions, though, and it can turn round: in a week from [post 22](hrn-022), the more careful harness costs more per merged change. And the formula still leaves out the work of redoing what was rejected, and of repairing what escaped.

### What public comparisons show

The same sum works for models. Every token of Claude Opus 5.5 costs twice as much as one of Sonnet 5.5. On a part of the SWE-bench Pro benchmark, Opus at low effort solved about as many tasks as Sonnet at its default effort, and one *solved* task cost only about 7% more. The figures are [Anthropic's own](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence), about its own models.

Sunil Kumar Dash [ran eight harnesses](https://composio.dev/content/best-ai-agent-harnesses) on the same 25 office tasks with the same model, Kimi K3, and the same tools, those of the author's company (Composio, 4 August 2026). In our grades that is *controlled* ([post 04](hrn-004)). One success cost between an estimated 0.46 and 1.96 dollars. The cheapest harness passed 20 tasks, and the dearest 19.

Four times the price for the same work makes a good headline. Look closer, though. One harness causes most of the gap, and the other seven lie between 0.46 and 0.72. Each task ran once per harness, the costs are estimates from 24 tasks, and the dearest, Claude Code, had to work with a model from another maker. So the harness probably changes the bill. By how much, you have to measure on your own tasks.

---

## 8. Harness-as-a-Service

[Post 20](hrn-020) introduced the name: with **Harness-as-a-Service** (HaaS) you no longer buy an answer from a model, you buy a running agent. Vivek Trivedy, who [coined it](https://www.vtrivedy.com/posts/claude-code-sdk-haas-harness-as-a-service) in September 2025, meant a software development kit (SDK) that ships a finished harness. By now, vendors will run it for you too.

![Three columns. A model API keeps only the model inside the vendor's boundary and bills tokens. An SDK that you host runs the vendor's loop, tools and context management in your process, and you pay tokens and your own compute. A hosted harness holds the loop, the tools' sandbox, context management and state inside the boundary and bills tokens plus runtime.](diagrams/02-llm-api-vs-haas.svg)

*What crosses to the vendor's side in each case, and what is on the bill. Some vendors let you keep the sandbox on your own machines.*

The words sound alike, so ask what you are renting. With **Claude Managed Agents** and **LangSmith Managed Agents**, the vendor supplies the loop. Both are in beta. **Amazon's AgentCore Runtime** is only the room: "The orchestration loop is yours", say the [docs](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-vs-runtime.html). Its sibling, AgentCore harness, brings the loop as well and runs inside that room.

In every case you pay for the model's tokens too. Then a second meter starts, and we are back in the taxi. What does it do at the red light?

| Service | Runtime price | While nobody works |
|---|---|---|
| Claude Managed Agents | 0.08 dollars per session-hour ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)) | stops when the session is `idle`, for example while it waits for your approval |
| AgentCore Runtime | 0.1276 dollars per hour for a virtual processor (vCPU) and 0.0169 per gigabyte of memory, on Arm ([pricing](https://aws.amazon.com/bedrock/agentcore/pricing/)) | the processor is free while it waits; memory is billed until the session ends, and what lies unused is released after two minutes |
| LangSmith Managed Agents, on its Agent Server | 0.072 dollars per hour for the small serverless size; paid plans include one ([billing](https://docs.langchain.com/langsmith/billing), [plans](https://www.langchain.com/pricing)) | runs on until the server scales down, by default after a *week* without a request |

All three were checked on 24 December 2026. The last row deserves a second look. A paid small server with one request a week never goes to sleep, and costs about 52 dollars a month. If it goes to sleep after one hour instead, that falls to about 30 cents.

[`rent_or_build.py`](codebox) puts the first two meters beside our run, with one vCPU and 2 GB, busy for a third of the time:

```text
36-second run: session-metered $0.0008, resource-metered $0.0008 (0.24% of the short run's $0.3293 token bill)
eight-hour run: session-metered $0.6400, resource-metered $0.6107
eight hours with the CPU busy throughout: $1.29
```

For a short run, the second meter is a rounding error. For eight hours it is a line on the bill.

> **Watch out.** A rented harness may have a ceiling, and you still have to know how it counts. Claude Managed Agents accepts a [session budget](https://platform.claude.com/docs/en/managed-agents/budgets) in dollars, but only when you create the session. It is checked between requests, so the last one can go past it, once for each thread that is running. On a scheduled deployment it limits each session and not their sum. For the month, you need a ceiling of your own.

---

## 9. Build against rent

You can climb in three steps: build your own harness, adopt an SDK, or rent the running service. [Post 20](hrn-020) sorts products by who owns the loop. Here we ask what each step costs, and what it costs to go back.

![Three cards climbing on two axes, more of the harness bought across and a higher cost to leave upward: build, owning all of it; adopt an SDK, buying the loop, tools and context management; rent a hosted harness, buying the session, the sandbox and state too. A note gives the crossover of 1.5 million runs a month.](diagrams/03-build-vs-rent.svg)

*Each step takes more work off you, and is harder to undo.*

| Question | Speaks for renting | Speaks for building |
|---|---|---|
| **Volume** | anything below the crossover, which we work out next | millions of runs a month, *and* a runtime bill that hurts |
| **Control** | the vendor's exits, checks and context rules suit you | you need one that the vendor does not offer |
| **Difference** | the harness is plumbing, and your value lies elsewhere | the harness is what your customers pay for, and competitors can rent the same one |
| **Leaving** | your tools and prompts stay portable | the session format, the permissions and the traces would be the vendor's |

Volume sounds as if it decided everything, so let's do that sum. Rent grows with the runs, and a team of your own costs roughly the same each month:

```text
monthly_runs_at_crossover = owned_monthly_cost / (rented_per_run - own_per_run_infra)
```

What do you own? The two harnesses of this series come to 803 lines together, and they still lack compaction, retries and a client for the Model Context Protocol (MCP) ([post 20](hrn-020)). The lines are cheap. The people who look after them are not. Count only what they cost *beyond* the people that a renting team needs too, here an illustrative 30,000 dollars a month:

```text
a fifteen-minute session: $0.02 of runtime; crossover at $30,000 a month: 1,500,000 runs a month
for eight-hour sessions at $0.64 each the crossover falls to 46,875 runs a month
```

One and a half million runs a month. If you make a few thousand, volume does not decide this. Even at 2,000 dollars a month, the crossover lies at 100,000 runs. The compute that you would pay for yourself makes the denominator smaller and pushes the crossover up further. Very long sessions pull it down, and then the sum is worth doing properly. An SDK that you host is the step in between: no runtime fee but your own machines, and no loop to write.

> **Tip.** Before you rent, try to leave. Export one session with its history, tool calls and results, and see whether another program can read it. That takes an afternoon now. Later it takes a project.

---

## 10. Metering a run that can be billed

The numbers in this post need a meter inside the harness. Prices are the easy part. This is the core of [`run_meter.py`](codebox), at the rates of Claude Sonnet 4.6. It meters a *recorded* run, so do not use it as a live guard yet:

```python
def meter_run(calls, budget_usd=None, ttl="5m"):
    cost = seconds = 0.0
    for i, u in enumerate(calls):            # u: one call's provider-reported usage
        step = (u["input_tokens"] * IN_PRICE
                + u["cache_creation_input_tokens"] * IN_PRICE * WRITE[ttl]
                + u["cache_read_input_tokens"] * IN_PRICE * READ
                + u["output_tokens"] * OUT_PRICE)
        if budget_usd is not None and cost + step > budget_usd:
            return cost, seconds, f"budget: refused iteration {i + 1}"
        cost, seconds = cost + step, seconds + u["model_seconds"] + u["tool_seconds"]
    return cost, seconds, "completed"
```

Look at the three input fields. With caching on, `input_tokens` holds only what stands *after* the last breakpoint. The whole request is the sum of all three.

> **Find the mistake.** "The test stands before the addition," says a colleague, "so this function refuses the call that would cross the ceiling. We can put it straight into our loop." What does the colleague overlook?

<details>
<summary>Show the mistake</summary>

**The function already knows what the call will cost.** It reads `u`, the usage that the provider reports *after* a call. In a recording that is no problem. In a live loop, the call has been made and paid for by then. A live guard needs an estimate: the tokens about to be sent, plus the longest reply that you allow, as in [post 19](hrn-019). If a pause may have emptied the cache, count the whole request as a write.

</details>

Used on a recording, it answers a useful question: where would a ceiling of 0.25 dollars have stopped this run?

<details>
<summary>Show what the meter prints</summary>

```text
captured run: 12 calls written as JSON lines and read back
no cache                               $0.9378  36.0s  completed
rolling breakpoint, five-minute tier   $0.3293  36.0s  completed
rolling breakpoint, one-hour tier      $0.4196  36.0s  completed
ceiling $0.25, five-minute tier        $0.2369  27.0s  budget: refused iteration 10
companion CostMeter: $0.2993 for 12 calls (fresh input at 1.0x, no write premium)
companion with budget_usd=0.25: stops after 11 calls at $0.2698 by its own count, $0.2976 at the write price
```

"Companion" is the project of [post 26](hrn-026).

</details>

The project of [post 26](hrn-026) carries such a meter, `CostMeter`, and there it doubles as the budget exit. It simplifies in two places. It charges a cache write like normal input, so it reads 0.30 dollars where the bill says 0.33. And it asks whether the ceiling *has been* reached, so it can go over. Both are fine for a demonstration. For an invoice, compare your meter with the provider's bill once a month.

---

## 11. Make it run

The four scripts in the [code panel](codebox) need no network and no key. Prices stand at the top of each, with the date on which they were read.

## Case file: the bill for 500 school classes

The firm below is invented, and so are its numbers, except for the token prices. The rules come from this post.

You run the office of a firm that photographs schoolchildren. In autumn, 500 classes come in. For each one, an agent matches the portraits with the class list and the parents' orders, one run per class, on Claude Sonnet 5.6. A colleague then compares every class with its list for four minutes. In 400 classes all is well. In the other 100, two children have changed places somewhere, and the colleague sorts the class by hand.

Your dashboard says that the agent cost 50 dollars. The invoice says 141. Your boss would like to know who is wrong. This is an average run of 20 calls:

| Field | Tokens |
|---|---|
| `input_tokens` | 0 |
| `cache_creation_input_tokens` | 50,000 |
| `cache_read_input_tokens` | 570,000 |
| `output_tokens` | 10,000 |

> **Case question 1.** What happened?
>
> - **A.** The dashboard counts `input_tokens` and `output_tokens` and ignores the cache.
> - **B.** The provider has billed the 100 failed classes twice.
> - **C.** The cache is broken, so the history was billed at the full price.

<details>
<summary>Check your answer</summary>

**A.** The output costs $10{,}000 \times 10 / 10^6 = 0.10$ dollars per run, which is 50 dollars for 500 runs, exactly what the dashboard shows. The writes add 0.125 and the reads 0.057. Together that is 0.282 per run, or 141 dollars. The cache works well: 92% of the input was read from it. Without it, the autumn would have cost 670.

</details>

The boss is relieved, and has an idea. In a trial on 50 classes, Claude Haiku 5.5 got 30 right, and a run cost 1.7 cents instead of 28. The colleague's time costs 30 dollars an hour, so a check costs 2 dollars, and sorting a class by hand takes 20 minutes, 10 dollars.

> **Case question 2.** What do you recommend for the next 500 classes?
>
> - **A.** Haiku: a run costs a sixteenth, and the colleague checks every class anyway.
> - **B.** Sonnet: Haiku saves about 130 dollars in tokens and adds about 1,000 in work by hand.
> - **C.** Haiku with twice the ceiling, so that the failing runs can finish.

<details>
<summary>Check your answer</summary>

**B.** At 60%, Haiku leaves 200 classes to sort by hand instead of 100, and that is 1,000 dollars more. The tokens cost about 8 dollars instead of 141. The trial is small, so ask where the answer would turn: Haiku would have to get about 77% right, and 30 of 50 is well below that. C does not help, because these runs were not cut off. They finished with the wrong child.

</details>

Now the ceiling. A correct class saves the firm 10 dollars of sorting. The dearest class that came out right cost 60 cents. The boss proposes a ceiling of 10 dollars per run, "since that is what it is worth".

> **Case question 3.** Which arrangement is best?
>
> - **A.** 10 dollars, the value of a class that comes out right.
> - **B.** 6 dollars, because only 80% come out right and every class costs a check.
> - **C.** About 1 dollar, with a note in the log for every run that gets there.

<details>
<summary>Check your answer</summary>

**C.** The sum in B is right: $0.8 \times 10 - 2 = 6$ dollars is where a run stops being worth starting. But a normal run costs 28 cents. One that has reached a dollar is almost certainly lost, and the 5 dollars up to B's ceiling would buy nothing. The value tells you what you can afford, and the usual cost tells you when to look. Check afterwards that the ceiling has not stopped classes that would have come out right.

</details>

<details>
<summary>Close the case</summary>

You repair the dashboard, stay with Sonnet and set the ceiling to one dollar. Then you write the real bill on one page: 141 dollars for tokens, 1,000 for checking and 1,000 for sorting. That is 2,141 dollars, or 5.35 for each class that the agent got right. The tokens are 7% of it.

So the next improvement is not a cheaper model. In 71 of the 100 bad classes, two children have the same first name, and the agent looked no further. A small check now compares the surname and the order number before a run may end, and it hands over the pairs it cannot decide, two portraits instead of a whole class. The boss asks whether the dashboard could show that figure instead. It can.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Caching the head and forgetting the history, which is the part that grows.
2. Changing something near the front in the middle of a run, and paying for everything behind it again.
3. Setting the ceiling by what a *success* is worth, and paying for the failures as well.
4. Moving turns to a cheaper model without doing the sum again at today's prices.
5. Comparing harnesses by the cost of a run, and leaving the reviewer out of the bill.
6. Reading `input_tokens` as the whole request.
7. Renting a harness without asking what its meter does while nobody works.

---

## Further reading

- Anthropic, ["Prompt caching"](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and ["Pricing"](https://platform.claude.com/docs/en/about-claude/pricing): breakpoints, lifetimes, minimum lengths, usage fields and the price of a session-hour.
- Anthropic, ["Optimizing for cost and intelligence"](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence): the vendor's own measurements of caching, effort and cost per solved task.
- Amazon Web Services, ["Amazon Bedrock AgentCore pricing"](https://aws.amazon.com/bedrock/agentcore/pricing/), and LangChain, ["Billing"](https://docs.langchain.com/langsmith/billing): two other runtime meters.
- Vivek Trivedy, ["The Claude Code SDK and the Birth of HaaS (Harness as a Service)"](https://www.vtrivedy.com/posts/claude-code-sdk-haas-harness-as-a-service) (23 September 2025), and Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): the idea, and how it was taken up.
- Sunil Kumar Dash, ["8 Best AI Agent Harnesses in 2026: Performance, Cost, and Speed Compared"](https://composio.dev/content/best-ai-agent-harnesses) (Composio, 4 August 2026): eight harnesses, one model, with a candid list of limits.
- Databricks, ["What is an AI Agent Harness?"](https://www.databricks.com/blog/ai-harness) (17 June 2026): the case for one shared harness in a company, by a company that sells one.
- Faros AI, ["Harness engineering: A guide to building better AI coding agents"](https://www.faros.ai/blog/harness-engineering) (22 May 2026): what to measure once an agent is at work.
- [The economics of context](ctx-005) in *Context Engineering*: the price of one call.

## What to read next

- **[Post 24 - Build #1: a minimal agent harness from scratch](hrn-024):** a harness that returns one sum of tokens, and shows what a bill still lacks.
- **[Post 26 - Capstone: a long-running, trusted coding-agent harness](hrn-026):** the meter inside a harness that works for hours.
