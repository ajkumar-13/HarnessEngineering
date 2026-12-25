# 07 - Skills and MCP in the runtime

> **TL;DR.** A useful agent needs dozens of special abilities, and everything that you describe to the model is read again on every turn. In this post we keep the abilities on disk and load each one when a task asks for it, which is called **progressive disclosure**. Then we move a tool out of the harness altogether, with the **Model Context Protocol (MCP)**. The surprise is on the bill: a harness that carefully sends *fewer* tokens can end up paying more.

![A six-turn run drawn left to right. The tools block and the catalogue of eight skills never change. The pdf skill's two schemas are appended to the messages on turn 2 and the sql skill's on turn 4, and both stay to the end, while six of the eight skills on disk stay dormant.](diagrams/01-progressive-disclosure.svg)

*A skill arrives when a task asks for it. It arrives at the end of the request, so the front never changes.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **A skill loads in steps.** Its name and description are always in the window. The instructions follow when the model finds them relevant, and further files when the work reaches them.
- **A long tool list costs money and accuracy.** Five servers can fill 55,000 tokens with definitions, and Anthropic says that choosing gets worse beyond 30 to 50 tools. A cache helps with the first problem only.
- **Small toolsets need none of this.** Below ten tools, a plain list is better.
- **Append, never swap.** In our example, swapping schemas in and out sends the fewest tokens and is billed 2.57 times as much as appending. Under kinder cache rules it is still 1.32 to 1.78 times.
- **MCP moves the code and leaves the schemas.** The tool runs in another process. Its description still lands in the window, unless your client defers it.
- **Text from a server is untrusted twice:** in the results, and in the descriptions, which arrive before any call.
- **More skills are not better.** In one benchmark, tasks with four or more skills gained about half as much as the others. They were different tasks, so take it as a hint.

**Have ten minutes?** Read [Section 1](#1-skills-are-loadable-procedures) for the format, [Section 6](#6-append-never-swap) for the bill, and [Section 11](#11-curate-the-catalogue-not-just-the-window) for the choice between tool, skill and server.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 06 - Tools as the agent's hands: bash, code, and schemas](hrn-006).
>
> **Safe to skip?** You can skip this post if you can already say what each level of a skill loads, show with numbers why swapping the tool block loses the prompt cache, and trace an MCP call from the model to a server and back inside one turn.
>
> **After reading, you will be able to:**
>
> - Describe a skill as a loadable procedure and say which of its parts load at each level of disclosure.
> - Work out what an over-stuffed tool list costs per run, and use the published thresholds to decide whether a catalogue needs on-demand loading.
> - Implement progressive disclosure with a skill registry that matches triggers on whole words and initialises each skill once.
> - Show with token counts that appending discovered schemas keeps the cached prefix and swapping them destroys it.
> - Trace an MCP tool call from model to client to server and back inside the act step, validating the result and treating failure as an observation.
> - Choose a general tool, a skill or an MCP server by what each keeps out of the window and the process, and keep results out as well.

---

## 1. Skills are loadable procedures

Your kitchen tap drips, and you call a handyman. He sits down on your floor with a crate of manuals and starts to read aloud: boilers, garage doors, roof tiles. After forty minutes he reaches taps. He tightens something, says "Next step", and opens the boiler manual again at page one. He charges by the hour.

An agent with too many tools works like this. The harness sends the whole request again on every turn ([post 03](hrn-003)), and the description of every tool is part of it.

A better handyman leaves the manuals in the van and carries a card index, with one line for each. When he sees the tap, he fetches the one about taps. In an agent, that manual is a **skill**. Skills are "folders that include instructions, scripts, and resources that Claude can load when needed", says Anthropic's [announcement](https://www.anthropic.com/news/skills) of 16 October 2025.

One file in the folder decides when the rest is read. In the [Agent Skills format](https://agentskills.io/specification) it is `SKILL.md`: a header in YAML (YAML Ain't Markup Language) with a `name` and a `description`, and then the instructions.

```markdown
---
name: pdf-forms
description: Fill, flatten and extract fields from PDF forms. Use when the task
  mentions a PDF, an invoice, a form, or a scanned document.
---

# PDF forms

1. Inspect the form with `scripts/list_fields.py <file.pdf>`.
2. Fill fields from a JSON mapping with `scripts/fill.py <file.pdf> <map.json>`.
3. Always flatten before returning the file to the user.

Field-name conventions for the finance templates are in `REFERENCE.md`.
```

The format has no field for trigger words. **The description is the trigger**: the model compares your task with it and decides whether to open the folder. So it is written for matching, with the words that tasks really use.

The parts load at different times. Anthropic's [engineering article](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) (Zhang, Lazuka and Murag, 16 October 2025) counts the levels like this:

- **Level 1, always there.** "At startup, the agent pre-loads the `name` and `description` of every installed skill into its system prompt." The specification reckons with about 100 tokens for each skill.
- **Level 2, when it looks relevant.** "If Claude thinks the skill is relevant to the current task, it will load the skill by reading its full `SKILL.md` into context."
- **Level 3 and beyond, when the work gets there.** `SKILL.md` names further files, such as `REFERENCE.md`, "which Claude can choose to navigate and discover only as needed".

> **Good to know.** A line in the catalogue is cheap. In this post's scripts it costs 13 tokens, and a short tool schema, the description of a tool and its arguments, costs 79 on average. With such short lines, a hundred skills take less room than seventeen schemas. At the specification's 100 tokens each, they take 10,000 tokens.

Scripts can stay outside altogether: "Claude can run this script without loading either the script or the PDF into context." Only what the script prints comes back. The bulkiest part of a skill is often something that the model uses and never reads.

> **Watch out.** Loading is the model's decision, and nothing in the format enforces it. If a step must happen every time, a skill is the wrong place for it. Put it into a hook, which is code ([post 13](hrn-013)).

---

## 2. The cost of an over-stuffed tool list

How much does the reading aloud cost? Anthropic's page on its [tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool) (checked on 23 December 2026) gives a size. A typical setup with five MCP servers, among them GitHub, Slack and Sentry, "can consume ~55k tokens in definitions before Claude does any work". Tool search, which loads the three to five tools that a request needs, "typically reduces this by over 85 percent". Both are the vendor's own figures.

Those definitions are read on every turn. Here they are over a run of 20 turns:

| Catalogue | Definition tokens | Read over 20 turns | Input cost, no cache | Choosing the right tool |
|---|---|---|---|---|
| 5 focused tools (illustrative) | 1,500 | 30,000 | $0.06 | comfortable |
| 12 skills, about 24 tools (illustrative) | 8,000 | 160,000 | $0.32 | close to the limit |
| 5 MCP servers (cited) | 55,000 | 1,100,000 | $2.20 | well past the limit |

The price is 2 dollars per million input tokens, as in post 03: Claude Sonnet 5.6, on Anthropic's [pricing page](https://platform.claude.com/docs/en/about-claude/pricing) (checked on 25 December 2026). For the last row, $55{,}000 \times 20 = 1{,}100{,}000$ tokens, or $2.20.

That is the worst case. A **prompt cache** stores the front of a request and charges less for reading it again, as long as it is exactly the same. For this model, storing costs 1.25 times the normal rate for a lifetime of five minutes, and reading costs 0.05 times.

> **Predict first.** You switch the cache on for the five servers. The definitions never change, and no pause is longer than five minutes. What is left of the $2.20?
>
> - **A.** About half
> - **B.** About a twentieth
> - **C.** About a ninth

<details>
<summary>Check your prediction</summary>

**C.** We store the definitions once and read them on 19 turns. That is $1.25 + 19 \times 0.05 = 2.2$ times the normal price of one turn, instead of 20 times. So we pay 11%, or $0.24. A twentieth is the price of a reading. It leaves out the first turn, which costs more here than the other 19 together.

</details>

So why not cache everything and stop here? Because the definitions still fill the window, and the model still has to choose. The same page says that its ability to pick the right tool gets worse beyond 30 to 50 available tools. You see it as calls to the wrong tool, or as a doom loop, the same useless step again and again ([post 05](hrn-005)), when a plausible wrong tool half works.

Can a search choose better than a model with a long list? In one small study it did, although it was still wrong more often than right (RAG-MCP, [post 06](hrn-006)).

---

## 3. Progressive disclosure

**Progressive disclosure** means that a tool or a skill enters the window when the task needs it, and not at startup. The other way, **eager loading**, puts every schema into every request. That is simpler to build, and Section 4 shows when it is right.

Look again at the figure at the top. Eight skills lie on disk, one line each in the system prompt. Turn 2 names an invoice, and the `pdf` skill comes in. Turn 4 asks about the orders database, and `sql` joins it. The other six stay asleep. [Post 09](hrn-009) calls this a *preventative* move: it keeps bytes out, while clearing or compacting removes them afterwards.

How does the harness know which skill a turn needs? There are three ways, and you can combine them:

- **Match words.** The harness looks for trigger words in the task ("pdf", "invoice"). This is crude and costs nothing.
- **Search.** Turn the task and the descriptions into vectors and take the closest few, as retrieval-augmented generation (RAG) does for documents ([select strategies](ctx-009) and [RAG in depth](ctx-011) in *Context Engineering*). Use the description and not only the name, because similar tools have similar names. Rank the candidates again, because first scores over such short texts are noisy.
- **Let the model ask.** Offer one tool, `load_skill(name)`, and show the model the one-line catalogue. The model decides. Skills in the shipped format work like this.

> **Good to know.** Your own search can use Anthropic's path: it returns the names of the tools, and the interface expands them into full definitions. OpenAI has a [tool search](https://developers.openai.com/api/docs/guides/tools-tool-search) too. It hides whole functions only inside a namespace or an MCP server.

---

## 4. When disclosure is worth building

A van and a card index are a lot of trouble for a man who owns three manuals. Anthropic's page says when tool search starts to pay. One of these signals is enough:

| Signal | Threshold on the page | What it means for you |
|---|---|---|
| Number of tools | 10 or more | start to defer |
| Size of the definitions | more than 10k tokens | the list has become a line on your bill |
| Selection accuracy | falling as the toolset grows | you are near the 30 to 50 tools of Section 2 |
| Several MCP servers | 200 or more tools | defer from the first day |
| Growth | a library that grows over time | build it before you need it |

The page also names the opposite case. Plain tool calling fits better with fewer than ten tools, when every request uses every tool, or when all definitions together stay under 100 tokens. The extra machinery would then cost more than the schemas it removes.

> **Tip.** At any size, keep the three to five tools that you use most always loaded. Nobody should have to search for `read_file`.

---

## 5. A skill registry, in code

The first way, matching words, fits on one screen. In our teaching version a skill has a name, a one-line description, a list of trigger words, its tool schemas, and an optional `setup()` for slow preparation, such as opening a database. Real skills bring instructions and leave the choice to the model. The question of *where* the new text goes is the same for both.

> **Find the mistake.** A first version decides with this line whether a skill is needed:
>
> `any(t in task.lower() for t in skill.triggers)`
>
> The `git` skill has the triggers "git", "commit" and "branch". The task is: "Check that the digital signature is legitimate." What happens?

<details>
<summary>Show the mistake</summary>

**The `git` skill loads.** In Python, `in` looks for a piece of text anywhere, and "git" sits inside "di**git**al" and "le**git**imate". The window now carries schemas that nobody asked for, and the model may well call `git_log` on a document task. Compare whole words.

</details>

This is the heart of [`skill_registry.py`](codebox):

```python
    def matches(self, skill: Skill, task: str) -> bool:
        # word boundaries, not substrings: a "git" trigger must not fire on "legitimate"
        words = set(re.findall(r"[a-z0-9_]+", task.lower()))
        return any(t in words for t in skill.triggers)

    def tools_for(self, task: str) -> list:
        # progressive disclosure: base tools + only the skills this task triggers
        tools = list(self.base_tools)
        for skill in self.skills:
            if self.matches(skill, task):
                if skill.name not in self.loaded:
                    skill.setup()              # runs once, on first activation
                    self.loaded.add(skill.name)
                tools += skill.tools
        return tools                           # only these schemas go to the model
```

<details>
<summary>Show the rest of the class</summary>

```python
@dataclass
class Skill:
    name: str
    description: str                           # the catalogue line, always resident
    triggers: list[str]                        # words that signal the task needs this skill
    tools: list = field(default_factory=list)  # the tool schemas it exposes (post 06)
    setup: Callable[[], None] = lambda: None   # optional lazy initialisation

class SkillRegistry:
    def __init__(self, base_tools, skills):
        self.base_tools = base_tools
        self.skills = skills
        self.loaded: set[str] = set()

    def catalogue(self) -> list[str]:
        # cheap: one line per skill, never a schema
        return [f"{s.name}: {s.description}" for s in self.skills]
```

</details>

The set `loaded` makes sure that `setup()` runs once and not on every turn that happens to mention a PDF.

The script holds eight skills, three base tools (`bash`, `read_file`, `write_file`) and a run of six tasks. With `tools_for`, turn 2 sends the base tools and `pdf_extract` and `pdf_fill`. Turn 3 is about a text file, so the two are gone again. That looks like a tidy harness.

<details>
<summary>Show the script's output</summary>

The column "append" belongs to a second method, which Section 6 explains.

```text
catalogue: 8 skills, one line each; base tools: bash, read_file, write_file

turn  task                                         swap: tools_for() sends          append: disclose() adds
   1  List the files in the reports folder.        base + -                         -
   2  Extract the totals from invoice-march.pdf.   base + pdf_extract, pdf_fill     pdf_extract, pdf_fill
   3  Write the totals to totals.txt.              base + -                         -
   4  Query the orders database for March.         base + sql_query, sql_schema     sql_query, sql_schema
   5  Compare the two sets of totals.              base + -                         -
   6  Write a short summary to summary.txt.        base + -                         -
loaded after the run: pdf, sql; still dormant: 6 of 8

'Check that the digital signature is legitimate.': substring match fires git: True; word match fires git: False
```

</details>

---

## 6. Append, never swap

Here are three ways to run those six tasks. **Eager** puts all 13 skill schemas into the tool block from the start. **Swap** uses `tools_for`, so the block changes on turns 2, 3, 4 and 5. **Append** never touches the tool block and adds a new schema to the end of the conversation.

> **Predict first.** The cache is on. Which of the three costs the most in this run?
>
> - **A.** Eager, because it sends by far the most tokens.
> - **B.** Swap, although it sends the fewest.
> - **C.** Append, because the schemas pile up in the history.

<details>
<summary>Check your prediction</summary>

**B.** Swap sends about a third as many tokens as eager, and is billed for more. Eager sends a long list that is always the same, so most of it is read from the cache. Swap changes the front of the request on four turns, and the cache works from the front. Append does pile up, and what it piles up is cheap to read again.

</details>

| | Tokens sent | Reused from the cache | Billed, in token-equivalents |
|---|---|---|---|
| Eager | 8,946 | 7,393 (83%) | 2,311 |
| Swap | 3,183 | 506 (16%) | 3,372 |
| Append | 4,421 | 3,511 (79%) | 1,313 |

A **token-equivalent** is the price of one normal input token. Swap is billed 2.57 times as much as append. Eager caches well too, and still pays for all 13 schemas from the first turn. That gap grows with the catalogue.

The reason is the order of a request: first tools, then the system prompt, then messages. Anthropic's page on [tool use with prompt caching](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-use-with-prompt-caching) says that "a change at one level invalidates that level and everything after it". The tool block is that first level.

![A line chart of tokens reused from the cache on each of six turns, when a request may reuse only the one just before it. Eager loading reuses about 1,400 to 1,500 from turn 2 on, billed 2,311; append rises from 405 to 885, billed 1,313; swap reuses nothing on turns 1 to 5 and 506 on turn 6, billed 3,372.](diagrams/02-append-vs-swap.svg)

*The tool block changes on turns 2 to 5, and in the script each of those requests starts from nothing.*

<details>
<summary>Show the script's output</summary>

[`prefix_cache.py`](codebox) builds each request in that order and counts tokens with `tiktoken`'s `o200k_base`, a stand-in for the provider's own tokeniser. All counts are illustrative. Reused tokens cost 0.05 of the normal rate and all others 1.25.

```text
skill schemas: 13, 79 tokens each on average; catalogue lines: 8, 13 tokens each

turn   eager: sent  reused    swap: sent  reused    append: sent  reused
   1        1,427       0            405       0            405       0
   2        1,454   1,427            662       0            667     405
   3        1,480   1,454            458       0            693     667
   4        1,504   1,480            621       0            861     693
   5        1,528   1,504            506       0            885     861
   6        1,553   1,528            531     506            910     885

eager   sent  8,946  reused  7,393 (83%)  billed as  2,311 token-equivalents
swap    sent  3,183  reused    506 (16%)  billed as  3,372 token-equivalents
append  sent  4,421  reused  3,511 (79%)  billed as  1,313 token-equivalents
swap / append billed: 2.57 times
```

</details>

### How far these numbers reach

The script is stricter than a real cache. It lets a request reuse only the one just before it. A provider keeps older entries until they expire, so turn 3, whose tool block is that of turn 1 again, could still find turn 1. If we count that, swap falls to 2,336, or 1.78 times append. A second cache mark behind the three base tools, which never change, could bring it down to about 1.32 times. Append stays the cheapest.

The run is also tiny. Sonnet 5.6 caches nothing under 512 tokens, and some of these requests are shorter, so read them as a small model of larger ones. And all of this depends on the cache. Some providers want you to ask for it (post 03). Without one, the bill follows the tokens sent, and swapping would be the cheapest of the three.

### Appending in practice

So the rule is **append, never swap**. In the registry it is a second method, `disclose`, which returns only what is new:

```python
        new = []
        for skill in self.skills:
            if self.matches(skill, task) and skill.name not in self.loaded:
                skill.setup()
                self.loaded.add(skill.name)
                new += skill.tools
        return new
```

With Anthropic you declare all tools and mark most of them `defer_loading`. The model does not see those until it finds one, and then the definition is "appended inline as a `tool_reference` block in the conversation history. The prefix is untouched, so prompt caching is preserved". OpenAI's tool search also puts new tools at the end. A `SKILL.md` that the model opens with a tool is appended by itself, like any other result.

On Anthropic's newest models there is a second reason. A changed tool list can make the request fail with an error 400, because the model's earlier thinking is tied to what came before it. Instead you append a message that [adds or withdraws a tool](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/change-tools-or-instructions), which is still in beta.

> **Watch out.** The PDF work is done on turn 3, and removing the two schemas looks thrifty. It would change the middle of the history, and everything after that place has to be stored again. That is a swap under another name. Leave a loaded skill where it is until the run ends.

---

## 7. Skill registries and distribution

A skill is a folder, so you can put it under version control and share it, much like a software library. Anthropic published the format as an open standard in December 2025, so that the same folder can work in different products. That is also where three problems start.

**Names collide.** Join the skills and tools of three teams, and you get two tools called `search` and three versions of `create_ticket`. The tool search page advises a prefix for each service (`github_`, `slack_`). One search then finds the whole group, and the name says where a tool comes from.

**You run other people's code.** The scripts of a skill run in your agent's own environment, and its instructions go straight to the model. Anthropic advises using skills only from sources that you trust. Review an installed skill as you would review any other dependency ([post 14](hrn-014)). If you want more distance from a piece of code, that is a reason to choose an MCP server.

**An edited description changes behaviour.** Somebody polishes the text and drops the word "invoice". No code has changed, no test fails, and next week the skill no longer loads.

> **Tip.** Treat the description as part of the interface. Keep a handful of real tasks that must load the skill and a few that must not, and run them after each edit.

---

## 8. MCP: a tool behind a process boundary

A skill keeps *text* out of the window. MCP keeps *code* out of your process. The tool lives in a separate program, and the harness talks to it over a standard protocol. We need only the outline here, because *What The Hell is MCP?* covers [the architecture](mcp-002) and [the host's tool loop](mcp-011), and [tools and MCP](ctx-015) in *Context Engineering* looks at the tokens. The [specification](https://modelcontextprotocol.io/specification/latest) (revision 2026-07-28, still current on 23 December 2026) names three parts:

- **Host:** the harness. It runs the loop and decides when a tool is called.
- **Client:** a connector inside the host, one for each server. It sends messages in JSON-RPC 2.0, a way to call functions with JavaScript Object Notation (JSON). They travel over a local pipe (stdio) or the web (Streamable HTTP, [transports](mcp-004) in *What The Hell is MCP?*).
- **Server:** the program that owns the tool. It says what it offers and carries out the calls.

Because of this boundary, the same server works with any host that speaks the protocol. You can change the model or the harness, and the `create_ticket` server stays as it is.

> **Find the mistake.** A team has 40 tools in its harness and a window that is too full. "We move all 40 behind MCP servers," says the plan. "Then they live in another process, and the window is free again." What has the team mixed up?

<details>
<summary>Show the mistake</summary>

**The process and the window.** The code moves out. But the client asks the server for its tools with `tools/list`, and a simple client then shows every schema to the model, as if the tools were local. The model has to read a description before it can choose a tool. To shrink the window, the client must also defer the schemas.

</details>

In November 2025 Anthropic wrote that "most MCP clients load all tool definitions upfront directly into context" (Jones and Kelly, ["Code execution with MCP"](https://www.anthropic.com/engineering/code-execution-with-mcp)). That is changing: Claude Code now defers MCP tools [by default](https://code.claude.com/docs/en/mcp). The protocol does not do this for you, so look at what your client does.

There are two ways to keep the schemas out. One is the search step of Section 3.

The other presents a server as **code in folders**, with one file for each tool, and the model opens the files it needs. The same article gives the reason, "Models are great at navigating filesystems", and describes a workflow that fell "from 150,000 tokens to 2,000 tokens", a saving of 98.7%. That is one workflow, reported by the vendor. You also need a safe place to run the code that the model writes. [Post 08](hrn-008) comes to the file system from the other side.

---

## 9. Dispatching an MCP call inside the loop

For the loop, an MCP call is the act step of post 03 with two extra hops: from the model's request to the client, and across the boundary to the server.

![One loop turn in six steps across a process boundary: the model passes a tool call to the MCP client, which sends a JSON-RPC tools/call request to the server process, where create_ticket runs; the result returns, passes a validation gate and becomes the next observation, and a timeout or a wrong shape becomes an error observation.](diagrams/03-mcp-dispatch.svg)

*The tool runs in another process. The harness checks what comes back before the model sees it.*

In the current revision each request stands alone: it carries its own protocol version, and there is no session to keep open. The host lists a server's tools, keeps the list, and asks again when it may have changed. A server should return its tools in the same order each time, says the specification, and you know from Section 6 what a new order would do to your cache.

This is the call itself, from [`mcp_dispatch.py`](codebox):

```python
def validate(result: dict) -> dict:
    """Check the form of a result. This says nothing about what the text in it wants."""
    if not isinstance(result, dict) or not isinstance(result.get("content"), list):
        return {"error": "malformed tool result"}
    if result.get("isError"):
        return {"error": "tool reported an error", "content": result["content"]}
    return result

def call_mcp_tool(client, name: str, arguments: dict) -> dict:
    try:
        result = client.request("tools/call", {"name": name, "arguments": arguments})
    except (TimeoutError, ConnectionError) as exc:
        return {"error": f"{name} unavailable: {exc}"}   # the model reads this, and the run goes on
    return validate(result)   # check the form before the model reads it
```

The script has no real server. A stub prints the message that a client would send and returns a prepared answer. The interesting lines are the last two:

```text
server down:    {"error": "create_ticket unavailable: no response in 30 s"}
bad result:     {"error": "malformed tool result"}
```

<details>
<summary>Show the script's output</summary>

```text
client sends:   {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "create_ticket", "arguments": {"title": "Disk full on web-03"}, "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}}}
observation:    {"resultType": "complete", "content": [{"type": "text", "text": "TICKET-4417 created"}], "isError": false}
server down:    {"error": "create_ticket unavailable: no response in 30 s"}
bad result:     {"error": "malformed tool result"}
```

</details>

Two duties stay with the harness. **It checks the result**, as [post 06](hrn-006) checks the call on its way out. **It turns a failure into an observation**, so that the model reads "unavailable" and can try another way, instead of the run ending with a stack trace. The function above does this for timeouts and lost connections, and it marks a result that the server itself calls an error. It does not handle a server that asks for more input, which the protocol allows.

### Shape is not intent

`validate` looks at the form of an answer. It says nothing about what the text wants, and the model reads that text. A server, or somebody who can write into its data, may therefore try to give your agent orders. This is **indirect prompt injection**.

Invariant Labs showed it with the official GitHub server ([26 May 2025](https://invariantlabs.ai/blog/mcp-github-vulnerability)). They filed an issue in a *public* repository. An agent that was only asked to look at the open issues read it, and was led into "leaking data from private repositories". The flaw, they write, is not in the server's code. It has to be solved in the agent system.

> **Watch out.** Results are only half of it. A server's tool *descriptions* also go into the window, before the first call is made. Invariant Labs hid instructions there and called it tool poisoning ([1 April 2025](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks)). [Post 14](hrn-014) deals with both.

---

## 10. Keeping results out of the window, not just schemas

So far we have kept descriptions out. Results fill the window too: three calls in a row leave three results in the history, and the first two may be needed only once.

The alternative is to let the model write a short script that calls the tools. The results go to the script, and the model sees what the script prints. In Anthropic's words, "Tool results from programmatic calls are not added to Claude's context" ([programmatic tool calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling), checked on 23 December 2026). To add up 2,000 rows, you then pay for reading one number and not 2,000 rows.

It does not always pay. The same page reports three results of its own:

- An agent for project management with 75 tools needed roughly 38 percent fewer billed input tokens, at the same accuracy.
- On τ²-bench, where a turn makes one or two calls in sequence, the scores stayed the same and the cost *rose* by roughly 8 percent.
- In production, requests with 10 to 49 tools typically saved 20 to 40 percent of their tokens.

So use it when a turn makes many calls or fetches large results in between. One limit matters here: tools from Anthropic's MCP connector cannot be called in this way. For a single result that is too large, [post 09](hrn-009) writes it to disk and leaves a pointer.

---

## 11. Curate the catalogue, not just the window

If a sleeping skill costs one line, why not install two hundred? Because somebody has to maintain and review them, and because the model has to choose among two hundred lines.

There are measurements by now. SkillsBench ([Li et al., 2026](https://arxiv.org/abs/2602.12670)) gave agents 87 tasks with and without skills written for them. On average the skills raised the pass rate from 33.9% to 50.5%. Expect less yourself: the makers dropped tasks on which skills made no measurable difference, and they chose good skills. The details are less comfortable still:

- Tasks with one skill gained 18.0 percentage points, with two or three 19.0, and with four or more 10.1. These were different tasks, so the number of skills need not be the only reason.
- On 13 of the 87 tasks the skills made the result worse, for example by prescribing a heavy procedure where a light one would do.
- Skills that the agents had written for themselves left them *below* the runs without any skill, in all three set-ups that were tested.

So look for **the fewest skills that cover the work**, as post 06 does with tools. And ask first whether a skill is what you need:

| Mechanism | Take it when | Keeps out of the window | Keeps out of the process | Typical failure |
|---|---|---|---|---|
| General tool, such as `bash` | the ability is better composed than packaged | nothing | nothing | a wrong combination that the model must debug |
| Skill | it is one coherent job that you need now and then | its content, until loaded | nothing | it never loads, or always |
| MCP server | the system belongs to others, or should stay outside your process | nothing by itself | its code and dependencies | timeout, disconnection, or a hostile description |

Read down the two middle columns. Only the skill helps the window, and only the server moves code out. In the cache all three behave alike: what you add at the end is cheap, and what you change at the front is not.

---

## 12. Make it run

The three scripts are in the [code panel](codebox) and run offline: [`skill_registry.py`](codebox), [`prefix_cache.py`](codebox), which uses the skills and tasks of the first, and [`mcp_dispatch.py`](codebox).

## Case file: two red pandas for Friday

The zoo below is invented, and so are its numbers. The rules come from this post.

The keepers of a zoo work with an agent that has 46 skills: feeding plans, transport papers, enclosure checks and more. You look after the harness. On Friday two red pandas move to another zoo.

Last week a colleague tidied up. After each step of a job, the harness now takes the schemas of that step out of the tool block and puts the next ones in. A typical job used to send 610,000 input tokens and now sends 480,000. The input bill for it has quadrupled.

> **Case question 1.** Which figure in the usage report do you look at first?
>
> - **A.** The share of the input tokens that was read from the cache.
> - **B.** The number of skills that were loaded for each job.
> - **C.** The number of output tokens, because they cost more.

<details>
<summary>Check your answer</summary>

**A.** Fewer tokens at a higher price points to the *kind* of token. The report shows that cache reads fell from 88% of the input to 21%. With the rates of Section 2, the old job costs about 118,000 token-equivalents and the new one about 479,000. The tidying is a swap at every step. You go back to a fixed tool block and append.

</details>

> **Case question 2.** A keeper writes: "Get the crate papers for the red pandas ready." The skill for transport papers does not load. Its description says: "Handles CITES annexes and form TR-7." What do you change?
>
> - **A.** Load the full text of this skill at every start, so that it cannot be missed.
> - **B.** Rewrite the description with the words that keepers use, and test it on real requests.
> - **C.** Move the skill behind an MCP server, so that the model has to call it.

<details>
<summary>Check your answer</summary>

**B.** The model saw one line, and nothing in it sounds like crates or moving an animal. Answer A pays for the full text in every job, also when somebody only plans a feeding. Answer C moves the code and leaves a tool with the same unhelpful description.

</details>

> **Case question 3.** In the last three months, 31 of the 46 skills never loaded. Four others are feeding plans that differ in a few lines. It is Thursday noon, and several jobs are running. What do you do with the catalogue?
>
> - **A.** Delete the 31 at once, because unused lines are the pure waste that we want to avoid.
> - **B.** Leave everything as it is, because a sleeping skill costs only one line.
> - **C.** Merge the four, go through the 31 with the keepers, and use the new list for new jobs only.

<details>
<summary>Check your answer</summary>

**C.** Four near-copies make the choice harder, and one of them will be wrong some day. "Never loaded" is a question and not a verdict: some skills have a bad description, and one covers an animal that has got out. The catalogue stands in the system prompt. If you change it under a running job, that job's history has to be stored again.

</details>

<details>
<summary>Close the case</summary>

From today, new jobs get the fixed tool block and a better description of the transport skill. Jobs that are already running finish as they are. The keeper starts the request again, and on Friday the red pandas travel with papers that a person has checked. The catalogue goes through a proper review next week. The skill for an escaped animal stays, and a printed copy hangs by the telephone, because in an emergency nobody should wait for a model to choose the right line.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Building a loading mechanism for nine tools, or listing two hundred without one.
2. Matching triggers inside other words.
3. Changing the tool block, or taking a loaded skill out, in the middle of a run.
4. Judging the saving by tokens sent instead of by the bill.
5. Expecting MCP to empty the window, or a skill to isolate code.
6. Checking the shape of a server's text and then trusting what it says.

---

## Further reading

- Anthropic, ["Introducing Agent Skills"](https://www.anthropic.com/news/skills) (16 October 2025), and Zhang, Lazuka and Murag, ["Equipping agents for the real world with Agent Skills"](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills): what skills are, and the levels of disclosure. The [Agent Skills specification](https://agentskills.io/specification) has the format.
- Anthropic, ["Tool search tool"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool): the 55k tokens, the 30 to 50 tools, and the thresholds.
- Anthropic, ["Tool use with prompt caching"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-use-with-prompt-caching): what invalidates the cache, and why deferred loading does not. For the prices, see [the economics of context](ctx-005) in *Context Engineering*.
- Anthropic, ["Programmatic tool calling"](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling): the results of Section 10.
- Adam Jones and Conor Kelly, ["Code execution with MCP"](https://www.anthropic.com/engineering/code-execution-with-mcp) (4 November 2025): servers presented as folders of code.
- [Model Context Protocol specification](https://modelcontextprotocol.io/specification/latest) (revision 2026-07-28).
- Invariant Labs, ["GitHub MCP Exploited"](https://invariantlabs.ai/blog/mcp-github-vulnerability) (26 May 2025): the attack of Section 9, step by step.
- Gan and Sun, ["RAG-MCP"](https://arxiv.org/abs/2505.03275) (6 May 2025), and Li et al., ["SkillsBench"](https://arxiv.org/abs/2602.12670) (2026): a search that picks the tool before the model sees it, and what skills are worth, measured.
- ai-boost, ["awesome-harness-engineering"](https://github.com/ai-boost/awesome-harness-engineering) (2026): a reading list with a heading for skills and MCP.
- [The MCP server build](ctx-029) in *Context Engineering*: the other side of the boundary, built from end to end.

## What to read next

- **[Post 08 - State and the filesystem: durable memory and git as state](hrn-008):** where a loaded skill leaves its work, on disk and under git.
- **[Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011):** how to check the work that all these tools make possible.
