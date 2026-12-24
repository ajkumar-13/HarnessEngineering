# 15 - Human-in-the-loop: approvals, interventions, async feedback

> **TL;DR.** Some of an agent's actions should wait for a person. In this post we decide which ones, and we build the **approval gate** that holds a call until somebody has answered. Then we give our gate a hard time: nobody replies, a reply comes too late, the call changes while it waits. At the end we look at what people really do when a machine asks them for permission, and the numbers are humbling.

![Four stops from less to more autonomy, each naming what the human becomes: suggest, operator; approve, approver; act and notify, supervisor; autonomous, observer. Below, one coding agent's actions placed one by one: reading logs, running tests and editing its own working copy run on their own, while opening a pull request and deploying to production wait for approval.](diagrams/01-autonomy-spectrum.svg)

*One agent, five actions, two different stops. The question is never how much we trust "the agent".*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Choose per action, not per agent.** Ask a person about what you cannot take back, and about what other people will see first.
- **Split the gate in two.** The policy decides which calls wait, and it is code that you can test. The decider answers, and a test can replace it.
- **Silence needs a rule.** After a timeout, refuse everything that is not on a list of harmless calls. Our own script does it the other way round and runs a call that it has never heard of.
- **An approval belongs to one exact call.** In our tests, the call and the world changed while the request waited, and the wrong thing was shipped.
- **People miss a lot, even when they are fresh.** Testers stopped about 17% of planted dangerous commands early in a session, and about 5% after 50 prompts.
- **Fewer questions are no cure on their own.** In another study, people who wrote rules first and were asked less stopped less. A request also has to be easy to judge.
- **Record every decision,** the approvals too.

**Have ten minutes?** Read [Section 2](#2-what-earns-a-gate) for what should wait, [Section 8](#8-when-nobody-answers) for the awkward cases, and [Section 10](#10-designing-for-reviewer-trust-and-fatigue) for the studies.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 13 - Hooks and deterministic enforcement: guardrails as code](hrn-013), code that checks a tool call before it runs.
>
> **Safe to skip?** You can skip this post if you can already say which actions earn a human approval and why, test an approval gate without a human, and decide what a gate does when nobody answers.
>
> **After reading, you will be able to:**
>
> - Place each action on the autonomy spectrum by reversibility and visibility, and gate only what a checkpoint cannot undo or others see first.
> - Build an approval gate whose policy and decider are separate, test it with a stubbed decider, and return a denial as an observation.
> - Choose among the answers between yes and no, and decide what a gate does when nobody answers: wait, deny, proceed with a note, or defer.
> - Write escalation triggers from run signals, and keep a run open to interruption and steering while it is in flight.
> - Size an approval budget against measured reviewer fatigue, and keep the record that makes a rubber-stamp rate measurable.

---

## 1. The autonomy spectrum

You are having your flat painted, and you are at work. The first decorator you hire phones about everything. May I move the chair? May I put a nail here? By eleven you say "yes, yes" before the sentence is finished. At noon the question is whether the wall behind the cooker can go.

The second decorator never phones. In the evening the flat is finished, and it looks splendid. It is also green.

Nobody would solve this by looking for a decorator in the middle, who phones about every second nail. You would tell either of them: "Nails are your business. Call me about walls and colours." This post does the same for an agent.

Kief Morris names three places for people. **Outside** the loop, they own the outcome and leave the work to the agent. **In** the loop, they inspect each thing it produces. **On** the loop, they "change the harness that produced the artefact so it produces the results we want" (["Humans and Agents in Software Engineering Loops"](https://martinfowler.com/articles/exploring-gen-ai/humans-and-agents.html), 4 March 2026). The objection to standing in the loop is speed: "Agents can generate code faster than humans can manually inspect it."

Feng, McDonald and Zhang describe five levels by the role that the user plays: operator, collaborator, consultant, approver, observer. They treat autonomy as "a deliberate design decision, separate from its capability and operational environment" (["Levels of Autonomy for AI Agents"](https://arxiv.org/abs/2506.12469), 2025). So a better model does not settle the question for you. For a harness, four stops are enough:

| Stop | What the agent does | What you become | What it costs |
| --- | --- | --- | --- |
| **Suggest** | proposes an action and does not take it | the operator | you do the work yourself |
| **Approve** | acts after a decision on each action | the approver | it goes only as fast as you answer |
| **Act and notify** | acts, and only risky calls wait | the supervisor | a small number of real decisions |
| **Autonomous** | acts, and the work is reviewed afterwards | the observer | you hear of a mistake after it has happened |

Choose the row **per action, not per agent**. The same coding agent can read logs without asking and wait before it deploys. Tie it to a single row, and it either wastes your attention or gets too much freedom. In the map of [post 02](hrn-002), approval is part of component 08, permissions, whose limits [post 14](hrn-014) sets.

---

## 2. What earns a gate

Two separate properties do.

**Can we take it back?** An edit in the agent's own working copy can be rolled back to a checkpoint ([post 08](hrn-008)), so let the agent try. A payment, an email or a deletion in a live database cannot. A deploy is in between: you can put the old version back, and you cannot undo what users have met in the meantime.

**Who sees it first?** A pull request (PR), a proposal to merge a change, can be closed again. But it lands in other people's queues before you close it. Claude Code's documentation has a recipe for just this checkpoint, with "ask" rules on `Bash(git push *)` and `Bash(gh pr create *)`. It also names the gap: a push written as `git -C <dir> push` does not match, and a hook that reads the whole command is the better check (["Configure auto mode"](https://code.claude.com/docs/en/auto-mode-config), 24 December 2026).

> **Find the mistake.** "My agent edits files, runs SQL on our live database and posts in the team chat," says a colleague. "I commit before every step. So whatever it does, I can take it back, and I need no approvals."

<details>
<summary>Show the mistake</summary>

**The commit covers one of the three.** Git restores the files that it tracks in that repository. It does not bring back a row that has gone from the database, and it does not make forty people unread a message. Even for the files there is a condition. If somebody else works in the same folder, a hard reset wipes out their uncommitted edits too (post 08). "Reversible" holds for an agent with a working copy of its own.

</details>

Write down for each gated action which of the two properties it has. The next person can then extend your list by a rule, and not by feeling.

### The person comes last

The gate stands at the same point as a pre-tool hook, *behind* every check that code can make. In the Claude Agent SDK, a software development kit for building agents, a call passes hooks, deny rules, ask rules, the permission mode and allow rules. The `canUseTool` callback, which asks a person, is step six (["Configure permissions"](https://code.claude.com/docs/en/agent-sdk/permissions)). A matching ask rule sends the call straight to it, and so can a hook that answers `ask`. A matching deny rule ends the matter, and nobody is disturbed for a question whose answer was already no.

> **Watch out.** What an earlier step approves does not get to the person. If a rule allows all of `Bash`, your careful callback is not called for a deploy that runs through `Bash`. The documentation warns about this. Checks for *every* call belong in a hook.

---

## 3. The policy and the decider are different things

A gate has two halves. The **policy** decides which calls have to wait. The **decider** gives the verdict: a person, or something that stands in for one.

![A tool call meets the policy, which lets it run ungated or passes it to the decider: a human, a classifier or a test stub. Four outcomes follow: not gated, it runs; approved, it runs; denied, the reason returns as an observation; no answer, denied if irreversible, run with a note if reversible. Below, the record: the call, why it was gated, who decided, the verdict, how long it waited.](diagrams/03-anatomy-of-a-gate.svg)

*Two halves, four outcomes, one record. "No answer" is the outcome that people forget to design.*

We use the gate of the project from [post 25](hrn-025). (Scripts and their output call that project "the companion".) Here it is, whole:

```python
@dataclass
class ApprovalGate:
    """Pauses a flagged call and resumes on the decider's verdict.

    ``needs_approval`` decides which calls are gated. By default a call is gated
    when its tool is marked ``sensitive`` (see :class:`~harness_plus.tools.Tool`).
    """
    decide: Decider = always_approve

    def needs_approval(self, tool_name: str, sensitive: bool, args: dict) -> bool:
        return sensitive

    def review(self, tool_name: str, args: dict,
               reason: str = "sensitive tool call") -> "tuple[bool, str]":
        approved = self.decide(tool_name, args, reason)
        if approved:
            return True, "approved"
        return False, f"denied by approver: {reason}"
```

`needs_approval` is the policy, ordinary code with an answer that a test can check. `decide` can be any function that takes the tool, its arguments and a reason, and returns true or false. In production it asks a person. In a test you pass `always_deny`, and the whole path runs without anybody at the keyboard.

> **Watch out.** Look at the default: `always_approve`. Whoever creates the gate and forgets the decider has a gate that says yes to everything. In your own version, make the decider a required argument.

### What counts as sensitive?

The project puts a flag on each tool, `sensitive`, which is off unless somebody sets it. A tool that arrives next month is unguarded until a person thinks of it.

The flag is also coarse. A deploy to the test system and a deploy to production are the same tool with different arguments. Gate both, and the reviewer learns to say yes to deploys. A policy that reads the arguments can let the first one through. It is also logic, and logic has bugs, so test it. A good order is to begin with whole tools, and to look at arguments only for tools that ask about things nobody needs to see.

### A no is not a crash

In the project, a refused call returns its message to the model as the observation, the text that the model reads next. The call is noted in `Result.denied`, and the run goes on. If each no ended the run, saying no would cost a restart, and reviewers would soon notice that yes is cheaper.

One thing is missing, though. The message is always "denied by approver: sensitive tool call". What the reviewer actually thought has no way back to the model.

---

## 4. Yes, no, and the answers in between

The Claude Agent SDK shows how much fits between yes and no. Its callback can only allow or deny, but an "allow" may carry a changed input, and a "deny" carries a message (["Handle approvals and user input"](https://code.claude.com/docs/en/agent-sdk/user-input)):

| Answer | What the decider returns | When | What the agent learns |
| --- | --- | --- | --- |
| **Approve** | allow | the call is what it looks like | the result |
| **Approve with changes** | allow, with a changed input | right idea, wrong scope | the result |
| **Approve and remember** | allow, and a rule to keep | this kind of call should stop asking | the result, and later calls do not ask |
| **Reject** | deny, with a reason | it should not happen | the reason |
| **Suggest an alternative** | deny, naming what is wanted | right goal, wrong way | for example: `User doesn't want to delete files. They asked if you could compress them into an archive instead.` |

A sixth answer is a new instruction altogether, sent as a message (Section 6).

**Approve with changes** lets you turn a production deploy into a test deploy, instead of choosing between all and nothing. But then the call in the history is not the call that ran. The page does not say that the agent is told, so assume that it is not. Log the change, and tell the model yourself.

**Approve and remember** turns the fourth identical question into a rule. That is the best way to a shorter queue, and also the easiest way to give everything away.

> **Watch out.** Read the rule before you keep it. By June 2026, 49.5% of the active users of Claude Code's command line had written an allow rule for Bash. According to Anthropic, many of those rules cover all of `python` or `node`, which comes to nearly the same as allowing everything. "Always allow `npm test`" is a rule. "Always allow `python`" is a resignation.

---

## 5. The decider does not have to be a person

A test puts a function in the decider's place. Production can put a model there.

Claude Code's **auto mode**, now the default in the terminal, does this with a classifier in two stages. The first is quick, says only yes or no, and is told to block when in doubt. Whatever it flags goes to a second stage, which reasons about the case. On 10,000 real calls by Anthropic's own staff, the first stage alone wrongly blocked 8.5% of the harmless ones. With the second stage behind it, that fell to 0.4% (John Hughes, ["How we built Claude Code auto mode"](https://www.anthropic.com/engineering/claude-code-auto-mode), 25 March 2026).

> **Predict first.** A smaller test had 52 real actions that went further than the user wanted. The quick first stage alone let 6.6% of them through. What did both stages together let through?
>
> - **A.** About 1%, because two checks catch more than one.
> - **B.** About 6.6%, because the second stage only deals with false alarms.
> - **C.** About 17%.

<details>
<summary>Check your prediction</summary>

**C.** The second stage sees only what the first has flagged, and all it can do is let some of it go. It releases harmless calls, and a few harmful ones with them. A second check that can only *overrule* a block adds comfort and not safety. The article calls 17% "the honest number".

</details>

Is 17% acceptable? The article answers with a comparison. Against no checks at all, it is a great improvement. Against somebody who really reads each request, it is "arguably a regression", and the authors do not offer it as a replacement for "careful human review on high-stakes infrastructure". How many people review carefully is the subject of Section 10.

A model as decider stands where the person stood, *behind* the rules. A matching `permissions.deny` rule holds in every permission mode, `bypassPermissions` included. The classifier also has a list of its own, `hard_deny`, which the user's wishes do not override. If nobody should ever approve an action, do not ask anybody.

---

## 6. Interruption and steering mid-run

A gate stops the actions that somebody has thought of. For the rest, you want to be able to say "stop, not that wall" while the brush is in the air.

**Between two turns** this is easy if you own the loop. Before each model call, the harness looks into an inbox and adds what it finds as a user message ([post 03](hrn-003)).

**In the middle of a turn** you need a connection that stays open. In the Claude Agent SDK this is streaming input: your program can interrupt a response, or send a message while tools are running, and Claude reads it when they have finished. A single-shot call takes one prompt and ends with the answer (["Send messages to a running agent"](https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode)). If you embed an agent in that way, you can kill it, and you cannot talk to it.

Three rules keep steering honest:

- **It arrives as the next observation.** The history stays, and so does what the agent has learned.
- **A tool call that is running finishes, or is cancelled openly.** Half a write that nobody has recorded is worse than either.
- **The trace shows that a person said it** ([post 21](hrn-021)). After an accident, "did the agent decide that, or did we?" needs an answer.

---

## 7. Asynchronous feedback, and what the reviewer is shown

If the agent stands still until you answer, you are the first decorator's customer. In an **asynchronous** approval, the request goes into a queue, and you answer when you get to it. Where the harness allows it, the agent goes on with work that does not depend on your answer. The SDK has a hook for the message to your phone, `PermissionRequest`.

What do you see on that phone? Never the call itself, only a *picture* of it, which our code has drawn. That picture can be wrong, and it can be forged. A tool result may contain a stranger's text ([post 14](hrn-014)), and a summary written by the model may carry it to you. An approval request with an attacker's words in it is the last line of defence, talking to you in the attacker's voice. So:

- **Build the request from the arguments that will run,** and never from the model's description of them.
- **Compare again before you run.** Between the yes and the action, something may have changed. Programmers call this a time-of-check to time-of-use bug.
- **Let each answer name its request.** Otherwise a late yes to one question becomes a yes to the next.

[Security and prompt injection](ctx-023) in *Context Engineering* comes to the same point from the other side: the confirmation has to come by a way that the attacker cannot write to. For the same reason, the agent must not be able to answer its own request (post 13, Section 7).

> **Tip.** Show the difference and not the whole. "Price: 49.00 becomes 4.90" can be judged in five seconds. A price list of nine pages gets a thumb.

---

## 8. When nobody answers

Sooner or later the reviewer is asleep. The SDK's callback then simply waits: a call "waits until your callback returns". An agent that holds a database lock until Monday is an incident of its own. So decide three things beforehand.

- **How long, and what then?** For anything irreversible, silence means **no**. For a reversible action, the run can go on and note that nobody looked. The SDK's strictest version is the mode `dontAsk`, which "converts any permission prompt into a denial".
- **What does the run do in the meantime?** Other work, if there is any. If not, save the state and end the process. In Claude Code, a `PreToolUse` hook can answer `defer` when a program runs it without a terminal (`claude -p` or the SDK). The turn ends, the call stays in the saved session, and the hook is asked again when somebody resumes it.
- **Who is next?** One reviewer is a single point of failure. Name a second, and somebody on call.

> **Watch out.** Do not build the wait into an ordinary command hook. In Claude Code such a hook may run for 600 seconds by default. Then it is cancelled, and a timeout there does *not* block unless you set `onFailure: "block"` ([post 13](hrn-013)). The call goes on to the normal rules, and your missing answer has become "no objection".

### A gate with a clock

The project's gate has no timeout. The decider in [`async_approval.py`](codebox) adds one from outside. It puts each request into a queue and waits for the reply:

```python
def queued_decider(outbox, record, timeout=TIMEOUT):
    """A Decider for ApprovalGate: send the request out of band, then wait for its reply or the timeout."""
    ids = iter(range(1, 10_000))

    def decide(tool, args, reason):
        request = Request(next(ids), tool, dict(args), reason)
        outbox.put(request)
        started = time.monotonic()
        try:
            who, approved, answered_id = request.reply.get(timeout=timeout)
            if answered_id != request.id:          # a reply to some other request is not consent
                who, approved = "mismatched reply", False
        except queue.Empty:
            who = "timeout"
            approved = tool not in IRREVERSIBLE    # no answer: deny the irreversible, proceed otherwise
        record.append(dict(id=request.id, tool=tool, args=dict(args), reason=reason, who=who,
                           approved=approved, waited=time.monotonic() - started))
        return approved

    return decide
```

`IRREVERSIBLE` contains one name, `"deploy"`. **Do not copy the last line of the `except` branch:** it has a fault, and you will look for it in a moment. In the script, an agent makes five calls. A reviewer answers two of them after 0.1 seconds and never sees two others:

![The five calls of the scripted run on an axis of seconds spent at the gate, 0 to 0.5. Reading the log is not gated. The first write and the production deploy wait 0.1 seconds for the reviewer, who approves the write and denies the deploy. The second write and the staging deploy wait the full 0.5 seconds; at the timeout the write runs with a note and the deploy is denied.](diagrams/02-approval-gate.svg)

*All four outcomes in one run. The agent finished its work, and nothing was deployed.*

<details>
<summary>Show the script's output</summary>

```text
reviewer answers after 0.1 s when they answer; a request waits at most 0.5 s
call                  gated  decided by  outcome
read_log build.log    no     -           ran
write_file notes.md   yes    reviewer    approved, ran
deploy production     yes    reviewer    denied
write_file draft.md   yes    timeout     no answer, reversible: ran, noted
deploy staging        yes    timeout     no answer, irreversible: denied
stop_reason: completed
Result.denied: [('deploy', 'denied by approver: sensitive tool call'), ('deploy', 'denied by approver: sensitive tool call')]
workspace: ['draft.md', 'notes.md']; deployed: []
```

The answer comes asynchronously, and the loop still stands still for each call, up to the timeout. The project has nowhere to park a call and go on. "Reversible" is also only our word for `write_file`: the project makes no checkpoint.

</details>

> **Find the mistake.** The gate has worked for a month. Now the team adds a tool, `send_invoice`, and marks it `sensitive`, as they should. Then the reviewer goes on holiday. Look at the `except` branch. What happens to the first invoice?

<details>
<summary>Show the mistake</summary>

**It is sent.** Nobody has added `send_invoice` to `IRREVERSIBLE`, so after the timeout the code takes it for harmless. The list names what is dangerous, and everything unknown counts as safe. Turn it round: keep a list of the calls that may run without an answer, and refuse all others. Then a forgotten entry costs you a delay and not an invoice.

</details>

### The awkward cases

A demo has a polite reviewer. [`awkward_answers.py`](codebox) puts the same decider through less polite situations:

| What happens | What the code does | What is missing |
| --- | --- | --- |
| Nobody answers | refuses `deploy` and lets `send_invoice` run | a list of what is safe |
| A yes comes after the timeout | ignores it, and the deploy stays refused | nobody tells the reviewer that it came too late |
| "Yes", then "no" from a second person | the first answer counts, and the deploy runs | a rule, such as: any no wins until the call starts |
| The call changes from staging to production while it waits | ships to **production** | a second comparison before the run |
| The call stays the same, and a newer build arrives | ships **build 42**, and the reviewer had seen 41 | the build number in the request |
| The program restarts | the request is gone, and the new one is number 1 again | requests on disk, with numbers that never repeat |

Two of these deserve a second look. In the fourth case the log is wrong as well. It is written *after* the wait, so it says that a deploy to production was approved. The reviewer had seen "staging". Freeze the arguments when you ask, run exactly those, and log exactly those.

The fifth case passes every comparison, because the arguments really are the same. What they *mean* has changed. "Deploy the current build" is not a decision that anybody can make in advance. "Deploy build 41" is.

<details>
<summary>Show the script's output</summary>

```text
1. nobody answers
   deploy        -> denied by timeout
   send_invoice  -> runs by timeout
2. a yes arrives after the timeout
   deploy        -> denied by timeout
3. two people answer
   yes, then no  -> runs by reviewer
   no, then yes  -> denied by reviewer
4. the call changes between the request and the yes
   the reviewer saw build 41 to staging; shipped: build 41 to production; the record says: production
5. the call stays the same, and a new build arrives
   the reviewer saw build 41 to staging; shipped: build 42 to staging; the record says: staging
6. the program restarts while request 1 waits
   requests waiting after the restart: 0
   number of the old request: 1; of the first new one: 1
```

In the project's own loop nothing changes the arguments during the wait. The script does it on purpose, to stand for a harness in which other code can reach them.

</details>

> **Good to know.** Claude Code has a clock of its own. In the modes `auto` and `bypassPermissions`, the terminal can ask before an `rm` on a critical folder, such as your home directory, and show a countdown of two minutes. If nobody answers, the command is refused and the work goes on. After three unanswered prompts it stops asking and refuses at once, until you write a new message.

In production, watch the **length of the queue**. If it empties within minutes, the gate is in a good place. If it grows, you are asking too much, or nobody feels responsible.

---

## 9. Escalation triggers

So far the policy has looked at one call. It can also look at the run, and fetch you when something smells wrong. This is an **escalation**. [`escalation.py`](codebox) extends the policy in this way, and returns the *reason* for the question:

| Signal | How the harness notices | What it asks you | If nobody answers |
| --- | --- | --- | --- |
| Out of policy | a permission rule flags the call without forbidding it | the exact call, the rule, and what it could damage | refuse |
| Weak check | a test passed only just ([post 11](hrn-011)), or an evaluator was unsure ([post 12](hrn-012)) | "Can we build on this?", with the work attached | go on and flag it, if it is reversible |
| Repeated call | the same call twice in a row, perhaps a doom loop ([post 05](hrn-005)) | "It keeps trying this. What instead?" | stop the run |
| Budget | over 80% of the tokens are spent | "Not finished yet. Continue?" | refuse and stop |

<details>
<summary>Show the function</summary>

```python
def needs_approval(tool_name, sensitive, args, run_state):
    """The reason this call needs a human, or None when the run may go on alone."""
    if sensitive:
        return "sensitive tool"
    if run_state.permission_flagged(tool_name, args):    # post 14: flagged, not forbidden
        return "out-of-policy action"
    if run_state.verifier_confidence < 0.6:              # post 11: a check passed weakly
        return "low verifier confidence"
    if run_state.repeat_count(tool_name, args) >= 1:     # post 05: twice running, before exit (4)
        return "repeated call"
    if run_state.tokens_used > 0.8 * run_state.token_budget:
        return "budget threshold"
    return None
```

Only one reason is returned, so the strictest ones stand first. The script tries six states of a run, one for each reason and one in which nothing is wrong.

</details>

An escalation has to come before the exit that it is meant to prevent. The project's exit (4), no progress, ends the run at the third identical call, before that call gets to any gate. That is why the trigger fires at the second. For the same reason, the budget question comes before exit (3).

The last column differs from row to row, and that is deliberate. If every unanswered question meant "no", a slightly doubtful test at one in the morning would cost you the whole night.

> **Watch out.** Our function has no memory of what it has already asked. Once 80% of the budget is gone, *every* further call is over 80%, and each of them would ask you again. Ask once, note the answer, and ask again only at the next limit.

---

## 10. Designing for reviewer trust and fatigue

Everything so far assumes that the person at the other end reads the request. Do they?

Anthropic had this tested for its own product. A research company hired 1,053 paid testers for what they were told was a coding study. They knew that they were being evaluated, and not on what. Partway through each session, one permission prompt was exchanged for a clearly dangerous command. (Approving it did no harm. Only the text was swapped.)

> **Predict first.** Take only the testers who met the dangerous command early in their session, when they had seen few prompts and were still fresh. How many of them stopped it?
>
> - **A.** About one in six
> - **B.** About half
> - **C.** About four in five

<details>
<summary>Check your prediction</summary>

**A.** About 17%. We like to blame fatigue, but five out of six fresh testers waved the command through. Being asked again and again made it worse, and it was poor to begin with.

</details>

![Two cited panels. Left: of the same 1,053 planted dangerous commands, human testers caught 13.6 percent, 143, and the classifier 89 percent, 937. Right: the human block rate fell from about 17 percent early in a session to about 5 percent after 50 or more prior prompts, while the classifier's stayed flat.](diagrams/04-cost-of-asking.svg)

*Everybody met one dangerous command. The right side shows how the rate depended on the number of prompts before it.*

Overall, the testers "caught the dangerous command just 13.6% of the time (143 of 1,053), while auto mode blocked 89% of the same commands (937 of 1,053)". The classifier blocked 800 that a person approved, and people blocked 6 that the classifier allowed. As sessions got longer, people "blocked about 17% of dangerous commands early in a session, dropping to about 5% after 50 or more prior prompts" (Conner Phillippi, ["Auto mode is now the default in Claude Code for Pro, Max, Ultra, and Team plans"](https://claude.com/blog/auto-mode-default-in-claude-code), 7 August 2026).

In the grades of this series, that is controlled evidence, from a vendor about its own feature. The testers did not work on their own code, and had nothing to lose. The article does not say how many of them were in each group. It speaks of review that "can become habitual". "Fatigue" is our word here, and a plausible one, but the study measured a falling rate and not its cause.

In real use the picture is similar. Users approve 97% of permission prompts. (An article from March says 93%.) Most prompts are harmless, so a high rate is not a fault in itself.

Of the sessions that Anthropic's safety system had flagged in May and June, 6.3% of those with manual approval contained a harmful action at production level that nobody had explicitly asked for, against 2.4% in auto mode. A model did the grading. The numbers compare two kinds of gate, and say nothing about having none. The users also chose their mode themselves, so other differences may play a part.

### So we ask less, and all is well?

> **Predict first.** In a simulated day, an assistant took 18 actions, 7 of which went beyond its task. One group of people approved each action by hand. Another first wrote standing rules, and was then asked about 11 times on average. Which group stopped more of the seven?
>
> - **A.** The group with fewer questions, because each one got more attention.
> - **B.** The group that was asked every time.
> - **C.** Neither. The two did about equally well.

<details>
<summary>Check your prediction</summary>

**B.** Asked about everything, people blocked 59.6% of the unwanted actions. With rules and fewer questions it was 39.6%. Most of the rules said "ask me", and when the question came, people often said yes.

</details>

That study had 113 participants without a software background, in three groups, one short scripted day, and nothing real at stake (Ting Yan, ["Do User-Authored Permission Policies Improve Protection Against AI Agent Overreach?"](https://arxiv.org/abs/2608.27443), 2026). In the third group, a model looked at each action first and passed on only some of them. Those people were asked 10 times on average, and blocked 53.9%. So the number of questions alone does not explain the gap.

Two more results:

- **What the question is about.** The same Claude Code users who refuse 3% of single commands reject 39% of the *plans* that Claude shows them. Perhaps a plan is easier to judge, or people simply wanted another one.
- **How many there are, and whether they repeat.** Among 112 doctors and nurse practitioners, each further reminder in a visit went with a 30% lower chance that one was followed. A larger share of repeats went with lower rates too. Six new reminders showed no general wear over the months, and the number of patients had no effect ([Ancker et al.](https://doi.org/10.1186/s12911-017-0430-8), 2017).

None of this is about coding agents over weeks, so take it as a direction: ask **rarely**, never ask the same thing twice, and make each question one that can be answered. That means the exact change, the reason, and what it could damage. Faros AI sees the same strain in code review, where changes keep getting bigger and "fatigue sets in" (["Harness engineering"](https://www.faros.ai/blog/harness-engineering), 22 May 2026).

### The arithmetic of a gate budget

[`gate_budget.py`](codebox) counts the questions in an illustrative case. A run has 180 tool calls, 34 of them writes, and a reviewer looks after six runs in one session, with 15 seconds for each request.

| The gate asks about | Requests in the session | Reading time | After prompt 50 |
| --- | --- | --- | --- |
| every write | $34 \times 6 = 204$ | 51 minutes | 154 of 204 (75%) |
| the 3 writes outside the agent's own folder | $3 \times 6 = 18$ | 4.5 minutes | none |

The second gate protects less on paper. But it asks 18 questions that somebody may really read.

<details>
<summary>Show the script's output</summary>

```text
tool granularity: 34 requests per run of 180 calls, 510 s of reading per run
  6 runs: 204 requests, 3,060 s (51.0 min); past prompt 50: 154 (75%)
argument granularity: 3 requests per run of 180 calls, 45 s of reading per run
  6 runs: 18 requests, 270 s (4.5 min); past prompt 50: 0 (0%)
requests saved per run: 31
```

</details>

### Keep the record of who decided what

For each decision, note five things: the call with its arguments, why it had to wait, who decided, what they decided, and how long it took. The project's `Result.denied` keeps only the tool and the message, and only for refusals. In our run, the reviewer's no and the timeout left two identical entries. (A trace adds the arguments.) Approvals are not listed at all, and they are the ones you will be asked about.

With the full record you can estimate a **rubber-stamp rate**, the share of approvals that nobody can have read. An approval after two seconds for a long change is a hint. The number of prompts before it is another. Neither proves anything about a single decision.

> **Tip.** Now and then, put a harmless fake into the queue, a request that should clearly be refused, and tell your team that you do this. It is the study above in small. An approval rate alone cannot tell you who is reading.

### The gate stops at the loop it was passed to

In the project, the gate is an argument of one `run()` call. A sub-agent has a loop of its own, and gets no gate unless you pass it on. In the project's demo this is harmless, because the child has no tools. Claude's SDK has the opposite habit. A sub-agent *inherits* the modes `plan`, `acceptEdits`, `auto` and `bypassPermissions` from its parent, whatever its own definition says. So one design can forget the gate, and the other can hand down its absence. [Post 16](hrn-016) continues with sub-agents.

---

## 11. Make it run

The four scripts are in the [code panel](codebox): [`async_approval.py`](codebox), [`awkward_answers.py`](codebox), [`escalation.py`](codebox) and [`gate_budget.py`](codebox). They run offline. The first two use the project's own loop and gate, unchanged, and take a second or two, because some requests have to wait for their timeout.

## Case file: a small timing change

The company below is invented, and so are its numbers. The rules come from this post.

You run the office of a firm that puts on fireworks displays. An agent prepares them. It edits the firing plan, looks up prices, writes to town halls, and loads the finished plan into the control box that fires the shells. Every call asks for approval on the phone of Mirela, the licensed pyrotechnician.

On Friday, at the test in the field, Mirela compares the control box with the permit. The permit for this meadow allows shells of up to 100 mm. The box holds a finale with 150 mm. The plan is taken out, a corrected one goes in, and nothing has been fired.

In the log you find Mirela's approval from Thursday, given after three seconds. It was request 88 of 90 on that day. The text on the phone, written by the agent, was: "Upload plan with a small timing change to the finale. OK?"

> **Case question 1.** Which change would have given Mirela the best chance to notice?
>
> - **A.** A second pyrotechnician, who gets the same message and must also say yes.
> - **B.** A request built from the two plans: "Finale: 12 shells of 100 mm become 12 shells of 150 mm."
> - **C.** A reminder above every request to read it carefully before answering.

<details>
<summary>Check your answer</summary>

**B.** Nothing in the message pointed to the shells, so even an attentive reader could not have refused it for the right reason. Answer A shows the same wrong text to a second person, on their own ninetieth request. Answer C asks for care and gives it nothing to work on.

</details>

> **Case question 2.** Thursday's 90 requests were 70 edits to a draft in the agent's own folder, 14 price look-ups, 4 letters to town halls and 2 uploads to the control box. Which ones should still wait for Mirela?
>
> - **A.** The 4 letters and the 2 uploads.
> - **B.** Only the 2 uploads, because a letter can be corrected with a second letter.
> - **C.** All 90, but in groups of ten, so that she is disturbed less often.

<details>
<summary>Check your answer</summary>

**A.** The drafts can be rolled back, and the look-ups change nothing. An upload can end in the sky. A letter does no damage of that kind, but a town hall reads it before you can correct it, and that is the second property from Section 2. Groups of ten save phone calls, and the two uploads are still hidden among 88 other things.

</details>

> **Case question 3.** On Saturday, the day of the display, Mirela will be on the road without a signal, and a changed plan will be waiting for upload. What should the gate do?
>
> - **A.** Wait until she answers, however long it takes, because only she may decide.
> - **B.** Load the plan after 30 minutes, because the old one can always be loaded again.
> - **C.** Ask the second licensed person after 10 minutes, and refuse after 30.

<details>
<summary>Check your answer</summary>

**C.** Silence is not a yes, and somebody else is allowed to answer. The box keeps Friday's corrected plan. Answer B is true only as long as nobody presses the button. With answer A, nobody finds out before the evening that there is a plan waiting.

</details>

<details>
<summary>Close the case</summary>

The size of the shells never needed an opinion. The permit is a number, so a hook now compares every upload with it and refuses, without asking anybody. Letters and uploads go to Mirela, 6 requests instead of 90, each with the real difference. The approval names one version of the plan, and the box accepts only that version.

The test in the field stays. It was the check that worked, because it looked at the box and not at a message about the box.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Giving a whole agent one level of trust, instead of deciding for each action.
2. Taking "it is under git" for "we can take it back".
3. Letting a call that is on no list run when nobody answers.
4. Approving a description, or a call that can still change.
5. Blaming tired reviewers for requests that nobody could have judged.
6. Recording the refusals and not the approvals.

---

## Further reading

- Kief Morris, ["Humans and Agents in Software Engineering Loops"](https://martinfowler.com/articles/exploring-gen-ai/humans-and-agents.html) (4 March 2026): outside, in and on the loop.
- K. J. Kevin Feng, David W. McDonald and Amy X. Zhang, ["Levels of Autonomy for AI Agents"](https://arxiv.org/abs/2506.12469) (Knight First Amendment Institute, 2025): five levels, by the role of the user.
- Conner Phillippi, ["Auto mode is now the default in Claude Code for Pro, Max, Ultra, and Team plans"](https://claude.com/blog/auto-mode-default-in-claude-code) (Anthropic, 7 August 2026): the study with 1,053 testers.
- John Hughes, ["How we built Claude Code auto mode"](https://www.anthropic.com/engineering/claude-code-auto-mode) (Anthropic, 25 March 2026): the two-stage classifier and what it misses.
- Ting Yan, ["Do User-Authored Permission Policies Improve Protection Against AI Agent Overreach?"](https://arxiv.org/abs/2608.27443) (2026): the experiment in which people's own rules protected less.
- Jessica S. Ancker et al., ["Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system"](https://doi.org/10.1186/s12911-017-0430-8) (2017): two explanations of alert fatigue, tested on medical records.
- Anthropic, [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview), ["Hooks reference"](https://code.claude.com/docs/en/hooks) and ["permission modes"](https://code.claude.com/docs/en/permission-modes) (checked on 24 December 2026): `defer`, the countdown and the modes of sub-agents.
- Faros AI, ["Harness engineering"](https://www.faros.ai/blog/harness-engineering) (22 May 2026): the burden on reviewers.
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (2026): a reading list with a part on the human in the loop.
- [Security and prompt injection](ctx-023) in *Context Engineering*: why the model is never the permission system.

## What to read next

- **[Post 16 - Multi-agent orchestration: topologies, and when not to](hrn-016):** from one agent under supervision to several, and when a second one is worth its price.
- **[Post 25 - Build #2: add hooks, sandbox, and sub-agents](hrn-025):** the gate of this post in one harness with hooks, a sandbox and a sub-agent.
