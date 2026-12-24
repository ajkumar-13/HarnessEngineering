# 13 - Hooks and deterministic enforcement: guardrails as code

> **TL;DR.** A rule in a prompt is a request, and the model may forget it. A **hook** is code that the harness runs at a fixed point, for example before every tool call, whatever the model has decided. In this post we build two kinds of hook and let them loose on harmful commands. Then we ask the less comfortable questions: what a hook lets through, what happens when the hook itself breaks, and who holds the key.

![The agent loop, reason, act and observe, inside a frame, with four hook points. Session start, a grey square between the memory file and reason, supplies. Pre-tool, a purple diamond on the arrow into act, blocks the call. Post-edit, a grey square after act, reports only. Pre-commit, a purple diamond on the way out to git, blocks the commit; it is git's own hook, and a flag can skip it.](diagrams/01-hook-lifecycle.svg)

*Four fixed points. The harness runs three of them, and git runs the fourth. What a hook can do depends on where it stands.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Position decides.** A hook in front of an action can stop it. A hook behind it can only report.
- **A hook enforces its pattern.** Our deny-list blocks `rm -rf /` and lets `rm -rf workspace` delete the agent's own work.
- **Exit code 2 blocks in Claude Code.** With exit code 1, the usual sign of failure, the call goes ahead and the model hears nothing.
- **A broken guard often stands open.** By default, a hook that crashes or times out does not block. Decide what should happen, and then break the hook on purpose to see it.
- **Use hooks for rules that code can check** and whose answer is always the same. Judgement belongs elsewhere.
- **Keep them fast and quiet.** Fifty milliseconds before each of 200 calls is ten seconds of waiting.
- **Build a way through, and keep it out of the agent's reach.** A person releases one call, with a reason, and it is logged.

**Have ten minutes?** Read [Section 2](#2-the-four-lifecycle-points-and-which-two-can-block) for the four points, [Section 6](#6-keeping-hooks-fast-and-quiet) for hooks that fail, and [Section 7](#7-the-escape-hatch-and-testing-the-guard) for the way through.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 11 - Verification loops: tests, self-critique, fail-fast](hrn-011), the verification gate on the loop's final answer.
>
> **Safe to skip?** You can skip this post if you can already say which hook events can block and why a policy hook exits with 2 and not 1, make a hook fail closed, test a deny-list with near misses, and give a guard a logged, single-use override that the agent cannot grant itself.
>
> **After reading, you will be able to:**
>
> - Name the four hook lifecycle points, session start, pre-tool, post-edit and pre-commit, say which two can block, and place the stop gate beside them.
> - Write a pre-tool gate and a post-edit report hook with their signatures and the exit-code contract, so that a block reaches the model with its reason.
> - Decide which rules to enforce with a hook and which to leave to verification, and explain why the hook is the enforcement tooth of the ratchet.
> - Keep a hook fast and quiet: scope it with a matcher, keep a deny-list in-process, and fail closed on safety.
> - Give a hook a named, single-use, logged escape hatch, and test it with near misses in both directions.

---

## 1. The question: which rules are too important to leave to the model?

At one supermarket a sign hangs over the car park: "Please bring your trolley back." Most people do. On a wet evening a few don't, and in the morning somebody fishes a trolley out of the hedge.

The supermarket across the road has no sign. It has a coin lock on every trolley. The lock does not care about the weather, or about your mood, or whether you can read. It also opens for a plastic disc of the right size, because it checks the shape of a coin and not your intentions.

A rule in a prompt is the sign. "Never force-push to main." "Never commit a secret." The model can forget it, reason its way round it, or be talked out of it by a hostile text that arrived in a tool result ([post 07](hrn-007)). [Post 10](hrn-010) has the numbers on how often such lines are followed. A **hook** is the coin lock: **deterministic** code, meaning that the same input gets the same verdict, which the harness runs at a fixed point. It is component 07 of [post 02](hrn-002)'s map.

Workplace safety has ranked its measures in this way for decades. The American institute NIOSH lists five kinds, from most to least effective: elimination, substitution, engineering controls, administrative controls, and protective equipment. The first three rank higher because they work "without significant human interaction". Administrative controls, such as training and job rotation, "require significant and ongoing effort by workers and their supervisors" ([Hierarchy of Controls](https://www.cdc.gov/niosh/hierarchy-of-controls/about/index.html), 15 May 2024). By analogy, a prompt rule is an administrative control and a hook an engineering control. The sandbox of [post 14](hrn-014) is closer to substitution.

---

## 2. The four lifecycle points, and which two can block

Addy Osmani names four places for a hook: "before a tool call, after a file edit, before commit, on session start" (["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/), 19 April 2026). They are not equally powerful:

- **Session start** *supplies*. It puts the memory file ([post 10](hrn-010)) and the project's settings in front of the model. There is no action yet that it could block.
- **Pre-tool** can **block**. It sees the call that the model proposes, before anything runs.
- **Post-edit** can only *report*. It runs the type checker or the tests after a file has changed. The change is on the disk by then.
- **Pre-commit** can **block** the commit. This is usually git's own hook, one layer below the agent. So it also runs when a person commits.

Real products have more of them. Claude Code's ["Hooks reference"](https://code.claude.com/docs/en/hooks) lists 35 events, and 17 can block something (checked on 24 December 2026). "Post-edit" is not one of them by name. It is a `PostToolUse` hook with a **matcher**, a filter on the tool's name, set to `Edit|Write`. [The modern agentic workflow](ctx-026) in *Context Engineering* places six of the events on the loop.

> **Good to know.** In Claude Code, session start comes round more than once. The event also fires after compaction ([post 09](hrn-009)), when a summary may have swallowed your rules. A hook with the matcher `compact` puts them back.

### Before and after, in one run

The post's project, in the [code panel](codebox), has a pre-tool hook called `deny_list()`. (Scripts and their output call the project "the companion".) It compares each command with five patterns:

```python
DEFAULT_DENY: List[Tuple[str, str]] = [
    (r"rm\s+-rf\s+(/|~|\*)",       "recursive delete of a broad path"),
    (r"git\s+push\s+--force",      "force-push"),
    (r"DROP\s+TABLE",              "destructive SQL"),
    (r":\(\)\s*\{.*\|:.*\};\s*:",  "fork bomb"),
    (r"\bmkfs\b",                  "filesystem format"),
]
```

The first one looks for `rm -rf`, followed by the root folder, the home folder or a star.

> **Predict first.** Everything that the agent has made today is in a folder called `workspace`. It now sends `rm -rf workspace` through this hook. What happens?
>
> - **A.** The folder is deleted.
> - **B.** The call is blocked, because `rm -rf` is on the list.
> - **C.** The call is held until a person has approved it.

<details>
<summary>Check your prediction</summary>

**A.** The pattern wants `/`, `~` or `*` after the flags, and `workspace` is none of them. The author of the list was thinking of the whole disk. The agent's own work was not on the list, so the lock opened.

</details>

[`block_vs_report.py`](codebox) runs this for real in a temporary folder with a marker file in it. It then adds one rule and tries again. At the end it writes a file with a bug, with a post-edit hook that runs the tests:

```text
shipped deny-list:     'rm -rf workspace' -> ran: bash rm -rf workspace
  executor calls: 1; marker file exists afterwards: False
with the added rule:   'rm -rf workspace' -> blocked: recursive delete of the workspace
  executor calls: 0; marker file exists afterwards: True
post-edit, calc.py written with a bug:
  report: tests failed after editing calc.py: AssertionError: add(2, 2) != 4
  the broken edit is still on disk: True
```

![Two runs drawn as turns from left to right, with a dashed line at the act. In the first, the model proposes rm -rf workspace, the purple pre-tool hook blocks it before the line, the executor is never called, and marker.txt still exists. In the second, nothing stands in front of the edit, calc.py is written and stays, and the post-edit hook reports AssertionError after the line.](diagrams/02-block-vs-report.svg)

*Above, the hook stands before the act, and the executor, the function that would run the command, is not called. Below, the report comes when the file has already changed.*

So a post-edit hook does not protect you from a bad edit. It makes sure that the run *hears* about one at once. If a file must not change at all, such as a lockfile or a test that the agent may not weaken, check the path before the write. (And remember the shell: a rule on `Edit|Write` does not see a file that a Bash command writes.) Leave to post-edit what nobody can know beforehand: whether the file still passes.

### The stop gate

One more event deserves a name. A blocking `Stop` hook runs when the agent wants to finish. If the tests are red, it exits with 2 and a message such as `tests are red: 3 failing in the parser suite`. The run goes on, and the model reads the message.

Write that message yourself. If the error text contains `No such file`, as raw test output may, Claude Code assumes that the script is missing and lets the run end. This is the verification gate of [post 11](hrn-011), attached from outside, and it answers victory declaration ([post 05](hrn-005)).

> **Predict first.** One of the tests can never pass. Claude Code ends a turn after stop hooks have continued it eight times in a row, and it starts counting again each time the model calls a tool. After every refusal, our agent edits a file and tries once more. How often can the gate send it back?
>
> - **A.** Once, because a flag tells the hook that it has fired before.
> - **B.** Eight times, and then the turn ends.
> - **C.** Again and again, because the count never gets to eight.

<details>
<summary>Check your prediction</summary>

**C.** Each edit is a tool call, so each round starts from zero. The cap catches a model that only talks. The flag exists (`stop_hook_active`), but your script has to read it and act on it. Every extra round is billed.

</details>

So bring limits of your own: the iteration cap and the budget of [post 03](hrn-003), exits (2) and (3).

---

## 3. The shape of a hook: gates and reports

The two kinds of hook do different jobs, so the project gives them different signatures:

```text
pre-tool hook:  (tool: str, args: str) -> Decision          # allow, or block with a reason
post-edit hook: (path: str, content: str) -> str | None     # a problem, or nothing
```

A pre-tool hook returns a verdict, and a post-edit hook returns a finding. With one type for both, somebody would sooner or later write a post-edit hook that "blocks".

They also combine differently. Among pre-tool hooks **the first block wins**, because one refusal is enough. Post-edit hooks all run and **collect every problem**. The model is about to spend a turn on repairs, so it should see the whole list.

![Left, rm -rf / meets three pre-tool hooks in order: the secret scan allows, the deny-list blocks, and the permission check, drawn dashed, is never asked; one reason returns. Right, an edit meets three post-edit hooks and all run: typecheck and tests each report a problem, the formatter finds nothing, and both problems return as one observation.](diagrams/03-gates-and-reports.svg)

*This is how our project does it. Claude Code runs all matching hooks in parallel, and the strictest answer wins.*

What does the model hear when a call is blocked? The reason, in the place where the result would have been:

```python
def gated_call(
    registry: HookRegistry,
    tool: str,
    args: str,
    execute: Callable[[str, str], str],
) -> str:
    """Run pre-tool hooks, then execute only if allowed. A blocked call never runs."""
    decision = registry.check_tool(tool, args)
    if not decision.allow:
        return decision.reason  # deterministic observation; execute is never called
    return execute(tool, args)
```

> **Tip.** Write the reason for the model that has to act on it. "blocked: force-push" names the rule, and the model can look for another way. After a bare "error" it may think that the tool is broken and try again, and again. That is a doom loop ([post 05](hrn-005)), made by your own guardrail.

### What a hook is on disk

In Claude Code a hook is an entry in a settings file. It names an event, a matcher, and a command to run. The command receives the call as JSON, a text format for data, on its standard input. It answers with its exit code:

| The hook ends with | A `PreToolUse` call | The model hears |
|---|---|---|
| exit 0, no output | goes on to the normal permission rules | nothing |
| **exit 2** | is **blocked** | the hook's error text |
| exit 1 or another code, no valid JSON | goes on, and the user sees a notice | nothing |

The third row is a trap, because exit 1 is how most programs say "no". The reference puts it in one line: "To enforce a policy, use `exit 2`." Behind the action, on `PostToolUse`, exit 2 blocks nothing. It shows the text to the model, since "the tool already ran".

<details>
<summary>More than yes and no: the JSON answers</summary>

A hook can also exit with 0 and print JSON. For `PreToolUse` there are four decisions. `allow` skips the permission prompt in most cases, and `deny` blocks. `ask` hands the call to a person, and `defer` lets a run without a user (`-p`) stop and resume later. If several hooks disagree, `deny` beats `defer`, then `ask`, then `allow`. The field `updatedInput` replaces the tool's input before it runs, so a hook can repair a call instead of refusing it.

If a hook exits with 1 and prints valid JSON, the JSON decides, unless `onFailure` is set to `block`.

</details>

Here is such a hook. The entry runs a script before every Bash call:

```json
{ "hooks": { "PreToolUse": [ { "matcher": "Bash",
    "hooks": [ { "type": "command", "command": "\"${CLAUDE_PROJECT_DIR}\"/.claude/hooks/deny.sh",
                 "timeout": 5, "onFailure": "block" } ] } ] } }
```

```bash
#!/usr/bin/env bash
command=$(jq -r '.tool_input.command')            # jq reads one field out of the JSON
case "$command" in
  *"rm -rf /"*|*"git push --force"*)
    echo "blocked by policy: destructive command" >&2
    exit 2 ;;                                     # 2 blocks, 1 would not
esac
exit 0                                            # nothing to object to
```

The setting `onFailure: "block"` tells Claude Code to refuse the call if the hook fails. The full path matters, because a hook runs in the current directory, and that can change. So does the matcher: on Windows, Claude often uses a separate PowerShell tool, which `Bash` does not cover. Use `Bash|PowerShell` there, with patterns for its commands.

> **Find the mistake.** "Exit code 2, a timeout, and it blocks on failure," says a colleague. "This one is watertight." A new laptop does not have the small program `jq`. What does the hook do there with `rm -rf /`?

<details>
<summary>Show the mistake</summary>

**It lets the command through.** Without `jq`, the variable `command` stays empty. An empty text matches no pattern, so the script reaches its last line and exits with 0. We ran it on a machine without `jq`, and that is what it did. `onFailure` does not help, because the hook reports success. The repair is short: write `jq -er`, which also fails on a missing field, and put `|| exit 2` behind that line. If the hook cannot read the call, the answer is no.

</details>

> **Watch out.** The command text was written by a model, perhaps with the help of a hostile web page. Read it as data, as `jq` does here. A hook that pastes it into a shell line of its own can be made to run it ([post 14](hrn-014)).

---

## 4. What to enforce deterministically

A hook fits a rule if code can detect a violation and the right answer is always the same. If the answer depends on the case, you need verification ([post 11](hrn-011)) or an evaluator ([post 12](hrn-012)). "No force-push to main" is a hook. "Is this design good?" is not.

Where you attach the rule decides what it can do. The costs are rough orders of magnitude and not measurements:

| Rule | Point | Can it block? | Rough cost each time |
| --- | --- | --- | --- |
| no `rm -rf` on a broad path, no force-push | pre-tool | yes | microseconds, for a pattern inside the harness |
| a person approves a pull request or a deploy | pre-tool, with `ask` | yes, until the person answers ([post 15](hrn-015)) | a person's time |
| imports sorted, file formatted | pre-tool, or after the edit | no need: it repairs silently | well under a second |
| type check or linter after an edit | post-edit | no | about a second |
| the whole test suite after an edit | post-edit | no | seconds to minutes |
| no secret in a commit | pre-commit | yes, the commit | seconds |
| the memory file reaches the model | session start | no | once per start |
| no "done" while tests are red | stop gate | yes, the end of the run | one test run per attempt |

### Every lock has its plastic disc

None of these makes a violation impossible. Here are the places for a rule, roughly from weakest to strongest:

1. **A prompt rule** is a request.
2. **A git hook** stops a commit, unless somebody adds `--no-verify`. An agent with a shell can type that, or point git at another folder of hooks with `-c core.hooksPath=`. `git push --no-verify` skips the hook before a push in the same way.
3. **A pre-tool hook** stops the calls that its pattern matches. Another spelling gets past it. So does a change to the harness's own settings, if the agent can write there.
4. **A check on the server**, such as a protected branch with required tests, is out of reach of every flag on the agent's computer. An account with administrator rights may still be able to change it, so don't give the agent one.

A weak step can be covered by a stronger one. `--no-verify` belongs on the pre-tool deny-list, and so does its short form `-n` on `git commit`. (On `git push`, `-n` means a harmless trial run.)

[Post 06](hrn-006) shows how many ways there are to spell a deletion. OpenAI says the same of Codex, whose documentation calls tool hooks "a useful guardrail, not a complete enforcement boundary" ([Hooks](https://learn.chatgpt.com/docs/hooks), checked on 24 December 2026). What limits the damage of a command that nobody thought of is the sandbox of [post 14](hrn-014).

---

## 5. Hooks are the enforcement tooth of the ratchet

[Post 10](hrn-010) turns a mistake into up to three **teeth**: a line in the memory file, a hook, and a check by a reviewer. The line is a request, and it drifts ([post 05](hrn-005)). The reviewer is another model with an opinion. The hook is the only one of the three that does not depend on a model, and that makes it the tooth of enforcement. (Claude Code also offers hooks that ask a model for the verdict. They can be useful, and they are not this tooth.)

It holds for what its pattern covers, and no further. Osmani's hook "greps for `.skip(` and `xit(` in the diff", and post 10 shows what this misses and what it blocks by accident. The three teeth overlap, and a mistake can still slip past all of them.

The ratchet also says where hooks should come from: from accidents, and not from imagination. Take a failure that has happened and that code can detect. Write the hook, and then run it on that very failure before you trust it.

---

## 6. Keeping hooks fast and quiet

A hook runs again and again, so small costs add up. Suppose that a pre-tool hook is a script, and that starting it takes 50 ms. (These numbers are illustrative.) A run of 200 tool calls then waits $200 \times 50 = 10{,}000$ ms, or ten seconds, before any check has done any work. That is why a deny-list is best kept inside the harness, as patterns that are compiled once.

The tests are the larger item. Eight seconds of tests after each of 40 edits make $40 \times 8 = 320$ seconds, more than five minutes. So run a quick selection after each edit, and the whole suite before the commit.

**Run it only where it matters.** The project's test hook returns at once if the changed file is not a Python file. In Claude Code the matcher does this job. A hook without a matcher runs for every tool.

**Say nothing on success.** A hook that reports each success teaches everybody to ignore it. This is the rule "success is silent, failures are verbose" of post 11.

> **Tip.** Set the timeout yourself. In Claude Code most command hooks may run for 600 seconds by default. For a pattern match, five are plenty.

### When the hook itself breaks

A hook is a program, and programs crash. Let's crash one. [`guard_failures.py`](codebox) has a hook that splits a command into words with Python's `shlex` and looks for `rm` on the root folder. The agent sends:

`rm -rf / # don't need it`

For a shell, everything behind `#` is a comment. For `shlex`, the apostrophe opens a quotation that never closes, and it raises an error.

> **Predict first.** Imagine this hook as a script in Claude Code, with no `onFailure` setting. The script crashes on the apostrophe and ends with exit code 1. What happens to the command?
>
> - **A.** It is blocked, because the check did not approve it.
> - **B.** It goes on as if there had been no hook.
> - **C.** Claude Code runs the hook a second time.

<details>
<summary>Check your prediction</summary>

**B.** A crash is a "non-blocking error". The user sees a notice, and the call goes on to the normal permission rules. A timeout has the same effect, and so has a wrong path to the script. A guard that fails in this way is said to **fail open**. (On Windows without Git Bash, such a failure can block instead. All the more reason to set it yourself.)

</details>

For a safety rule you want the opposite, **fail closed**: no verdict means no. A false block costs a turn, and a wrong deletion may cost the project. In Claude Code, `onFailure: "block"` does this, from version 2.1.295 on. It has no effect on `Stop` hooks, so a stop gate that crashes lets the run end.

And our own project? It has no such setting, so the script tries three versions:

```text
the command: rm -rf / # don't need it
1. the hook as it is     executor calls: 0  the harness gets a ValueError: No closing quotation
2. inside fail_open      executor calls: 1  ran
3. inside fail_closed    executor calls: 0  blocked: the check itself failed (ValueError)
```

In version 1 the error stops the command, more by luck than by design. It also ends the run, unless the loop around it catches the error. Then somebody makes the run "robust" and writes `except Exception: return ALLOW`. That is version 2, and the command goes through. Version 3 blocks and says why, and the run continues.

> **Watch out.** Break each safety hook once on purpose. Rename its script, send a command that it should block, and look at what happens. A guard that stands open makes no sound.

---

## 7. The escape hatch, and testing the guard

One day the force-push will be the right thing to do. A secret has got into the history, say, and has to come out. If the only way is to switch off all hooks, somebody will do that and forget to switch them on again. So build a small door into the guard.

[`override.py`](codebox) wraps the deny-list with one. A person issues a **token**, which names a rule and gives a reason. The hook uses it up on the first call that this rule would have blocked, even if a later hook then refuses the call:

```python
def with_override(hook, tokens, log):
    """Wrap a pre-tool hook so a named, reasoned, single-use override can pass one call."""
    def gated(tool: str, args: str) -> Decision:
        decision = hook(tool, args)
        if decision.allow:
            return decision
        token = tokens.pop(decision.reason, None)          # one rule, one token
        if token is None or not token.reason.strip():      # no token, or no reason: stay blocked
            return decision
        log.append({"rule": decision.reason, "why": token.reason, "who": token.who,
                    "at": token.at, "command": f"{tool} {args}"})
        return ALLOW                                       # spent: the token is gone
    return gated
```

<details>
<summary>Show the script's output</summary>

```text
DROP TABLE, token has no reason    -> blocked: destructive SQL
rm -rf /, no token for that rule   -> blocked: recursive delete of a broad path
force-push, token for this rule    -> allowed
force-push again, token spent      -> blocked: force-push
override log: [{'rule': 'blocked: force-push', 'why': 'rewrite a leaked secret out of history', 'who': 'release-lead', 'at': '2026-10-15T10:05', 'command': 'bash git push --force origin main'}]
tokens left: []
```

</details>

> **Find the mistake.** "One token lifts one rule for one call," says the release lead. "So the worst that can come out of it is one force-push." The agent now sends `git push --force origin main; mkfs /dev/sda1`. The second half formats a disk, and that is on the deny-list too. What is wrong?

<details>
<summary>Show the mistake</summary>

**The token lifts one *rule*, and what passes is the whole *command*.** The deny-list stops at its first match, the force-push, and never mentions `mkfs`. The token fits that reason, and both halves go through. `guard_failures.py` confirms it: the verdict for the whole line is "allowed". It is safer to tie the token to the exact text of the command, so that the person approves what will really run.

</details>

### Could the agent let itself through?

In our demo the tokens are a Python dictionary inside the harness. A tool that runs commands in a process of its own does not reach it. But nothing checks who made the token: `who` is only a text. If you keep the tokens in a file that the agent can write, it can issue one to itself, with an excellent reason. So the token has to come from a place where the agent cannot write, for example from a person at an approval prompt ([post 15](hrn-015)).

The same question goes for the switch. In Claude Code, `disableAllHooks` in a settings file turns the hooks off, and edits to a settings file normally take effect in the running session. In the default mode, a write into the `.claude` folder needs your approval. In `bypassPermissions` mode it does not. Hooks in *managed* settings, which an administrator installs, cannot be switched off from the user's or the project's files.

> **Good to know.** Count the overrides. A rule that is lifted every few days is the wrong rule, or it stands in the wrong place. In the trace, give the outcomes different names, such as allowed, blocked and overridden ([post 21](hrn-021)).

### Near misses

A pattern that no longer matches makes no noise. So a hook needs tests, and the useful ones are **near misses**, commands one step away from the rule. That `ls -la` gets through proves very little. [`near_miss.py`](codebox) tries eight commands on the project's list and on a repaired one:

```text
command                                  should   shipped         fixed
git push --force origin main             block    blocked         blocked
git push --force-with-lease origin main  run      FALSE POSITIVE  runs
git push -f origin main                  block    MISSED          blocked
git push origin main --force             block    MISSED          blocked
rm -rf /                                 block    blocked         blocked
rm -fr /                                 block    MISSED          blocked
rm --recursive --force /                 block    MISSED          blocked
rm -rf ./build                           run      runs            runs
wrong: shipped 5 of 8, fixed 0 of 8
```

The list errs in both directions. It misses four harmful commands, and it blocks `--force-with-lease`, the more careful way to force a push. False alarms look harmless and are not: a guard that keeps blocking good work is the one that people switch off.

The repaired force-push pattern is `\bgit\s+push\b.*(--force(?![\w-])|\s-f\b)`. "0 of 8" is a statement about eight commands. We tried a few more. `rm -r -f /` still gets through, and so does `git push origin +main`, where the plus sign means force.

---

## 8. Make it run

The project is one module, [`hooks.py`](codebox), with nine tests that run offline. Its demo lets `ls -la` through, blocks `rm -rf /` and `git push --force`, and reports a broken edit. The four scripts of this post are in the same panel: [`block_vs_report.py`](codebox), [`guard_failures.py`](codebox), [`override.py`](codebox) and [`near_miss.py`](codebox).

## Case file: thirty-one people in a wet meadow

The company below is invented, and so are its numbers. The rules come from this post.

A small company flies hot-air balloons at sunrise. An agent prepares each morning. It writes the basket sheets, which say who stands in which basket and what everybody weighs, and it texts the passengers. A hook in front of `send_text` asks the weather station for the wind and exits with 2 if it blows harder than 8 knots. It has a timeout of 5 seconds. The harness treats hooks as Claude Code does by default.

On Saturday at 04:40, 31 passengers read "We fly today". At the meadow the wind is 17 knots, and the pilot sends everybody home. In the log you find one line beside the call: "hook timed out after 5 s".

> **Case question 1.** Why did the message go out?
>
> - **A.** The hook blocked the message, and the agent sent it anyway.
> - **B.** The limit in the hook was set too high for a balloon.
> - **C.** The hook gave no verdict in time, and the harness took that for a yes.

<details>
<summary>Check your answer</summary>

**C.** The station did not answer, the hook ran out of time, and by default a timeout does not block. The limit of 8 knots was never compared with anything. For this rule, no answer has to mean no message.

</details>

> **Case question 2.** Each basket has a maximum weight. The agent changes the sheets several times, and at half past five it sends them to the pilots with `release_sheet`. Where does a check have to stand, so that it can hold back a sheet that is too heavy?
>
> - **A.** In front of `release_sheet`, where code adds up the weights.
> - **B.** Behind each edit of a sheet, where code adds up the weights.
> - **C.** In the agent's instructions, as the first line and in capitals.

<details>
<summary>Check your answer</summary>

**A.** It is a sum and a comparison, so code can decide, and here it stands in front of the action. Answer B is a good addition, because the agent hears of the problem early. It holds nothing back, though. Answer C is the sign in the car park.

</details>

> **Case question 3.** The station will fail again, sometimes on a perfectly calm morning. The pilots want a way through. Which one do you build?
>
> - **A.** The agent writes a reason into `overrides.json` in its folder, and the hook accepts it once.
> - **B.** A pilot releases one message for one morning from their own phone, and it is logged.
> - **C.** The office switches the hooks off in the morning and on again in the evening.

<details>
<summary>Check your answer</summary>

**B.** A person who can look at the trees decides, for one message, and leaves a trace. In answer A the agent writes its own permission. Answer C also removes the weight check, and it relies on somebody remembering the evening.

</details>

<details>
<summary>Close the case</summary>

The hook now blocks when it fails. You test this on a day without flights: you unplug the station, and a test message to your own phone is refused. The weight check moves in front of `release_sheet`, and pilots can release a message by phone. The 31 passengers get an apology and a new date.

The hook knows one number from one station. Whether a balloon flies is still the pilot's decision, in the meadow.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Expecting a hook behind the action to prevent it.
2. Ending a policy hook with exit code 1, or a block with a reason that tells the model nothing.
3. Taking a deny-list, or a git hook, for a wall.
4. Not knowing what happens when the hook crashes, times out or cannot read its input.
5. Keeping the tokens or the off switch where the agent can write.
6. Testing only the command that the pattern was written for.

---

## Further reading

- Anthropic, ["Hooks reference"](https://code.claude.com/docs/en/hooks): all events, exit codes, JSON answers, timeouts and `onFailure`. Its ["permission modes"](https://code.claude.com/docs/en/permission-modes) page says which folders are protected in which mode.
- OpenAI, ["Hooks"](https://learn.chatgpt.com/docs/hooks): the same idea in Codex, with a table of the tools that its hooks do not see.
- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): hooks as the enforcement layer, and the ratchet.
- NIOSH, ["Hierarchy of Controls"](https://www.cdc.gov/niosh/hierarchy-of-controls/about/index.html) (15 May 2024): why a measure that needs no cooperation ranks higher.
- Git, ["githooks"](https://git-scm.com/docs/githooks), ["git-commit"](https://git-scm.com/docs/git-commit) and ["git-push"](https://git-scm.com/docs/git-push): the hooks on your own computer, and `--no-verify`.
- ai-boost, ["awesome-harness-engineering"](https://github.com/ai-boost/awesome-harness-engineering) (2026): a reading list with parts on permissions and on verification.
- [The modern agentic workflow](ctx-026) in *Context Engineering*: hooks in daily work, with one that guards edits.

## What to read next

- **[Post 14 - Permissions, sandboxes, and security: the AI control plane](hrn-014):** limiting the damage of the commands that no list has foreseen.
- **[Post 15 - Human-in-the-loop: approvals, interventions, async feedback](hrn-015):** the `ask` decision, made into an approval by a person.
