# 08 - State and the filesystem: durable memory and git as state

> **TL;DR.** The **context window**, the text that a model can read in one call, is a table that somebody is always about to clear. So we put the agent's work somewhere else: into files, under git, with a short note for whoever sits down next. We work out what that saves, and we undo a bad step. Then we kill a session in the middle of its work and see what the next one can still know, because a note can be out of date, and it can be cut in half.

![The agent loop, reason, act and observe, inside the context window, and a durable store on disk beside it: four files and a git history in which a bad step is reset to the last checkpoint. Act writes to disk; observe reads back on demand.](diagrams/01-filesystem-durable-state.svg)

*The model thinks in the window, and the work lies on disk. The harness moves things between the two, and git lets us undo what happened on the right.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Timing decides what stays in the window.** What the model needs on every turn stays. The rest goes to disk, with a pointer to find it again.
- **A tool result is paid for on every later turn.** In our example, a 25,000-token log costs 225,000 input tokens, and a pointer to it costs 135.
- **Git makes a step undoable.** Commit after a *verified* step, and roll back when the next one fails. Check every return code, and give the agent a working copy of its own, because a rollback also discards other people's uncommitted edits.
- **Products mean different things by "checkpoint".** Some commit, some copy the files they edit, and some save only the program's own variables.
- **A handoff file has four fields:** Spec, Done, Next and State. State names a commit, so that the next session can check the note against the files.
- **Replace a file in one step.** Write a temporary file beside it and rename. That protects you from a killed process, and a power cut needs more.
- **Most agent state is happy in plain files.** Move to a database when you can name the query that a file cannot answer.

**Have ten minutes?** Read [Section 4](#4-git-turns-state-into-something-reversible) for the undo, [Section 6](#6-handoff-files-state-that-outlives-the-window) for the note, and [Section 7](#7-writing-to-disk-is-not-the-same-as-having-written) for the half-written file.

</details>

> **Before you start.** State is component 03 of the eleven in [post 02](hrn-002). *Context Engineering* describes the same habit from the side of a single call, as its [write strategies](ctx-008).
>
> **Prerequisites:** [Post 03 - The agent loop: ReAct, control loops, and stopping](hrn-003), the agent loop and why the harness re-sends the history every turn.
>
> **Safe to skip?** You can skip this post if you can already say why an early tool result is paid for on every later turn, write a rollback and say whose work it can destroy, and write a handoff file that a fresh session can check before it trusts it.
>
> **After reading, you will be able to:**
>
> - Decide whether a piece of state belongs in the window or on disk by when it is needed, and use the filesystem as scratchpad and inter-step bus.
> - Work out what offloading one tool result saves a run, from its size, the turn it arrives and the iteration cap.
> - Checkpoint after each verified step and roll back a bad one under git, with the commit's return code checked, staging filtered and the clean scoped.
> - Write a handoff file that a fresh session can check and resume from, replace it atomically, and confirm that the write landed.
> - Choose between a flat file, SQLite and an index from the access pattern, the number of writers, partial-write safety and review.

---

## 1. The window is not where state lives

Half a harbour lies on your dining table. The jigsaw has 5,000 pieces, and about 2,600 are in place. The rest lie around it in small heaps, sorted by a system that only you understand. It is five o'clock, and at seven eight people want to eat here.

You can save the evening *and* the harbour, but not by remembering harder. The finished part slides onto a board and under the bed. The heaps go into labelled boxes. And you write a note: "Sky is in the blue box, by shade. Next: the crane. The left edge is wrong, don't build on it."

An agent's context window is such a table. The model has no memory between calls, so the harness sends it the whole history again on every turn ([post 03](hrn-003)). As a place to keep the work, that has three faults:

- **It gets cleared.** A crash or a reset takes everything that was only there.
- **It charges rent.** Each item in it is paid for again on every later call.
- **It is small beside the work.** Windows are large today ([long context against RAG](ctx-025) in *Context Engineering* has the numbers), but the work gets worse before they are full. That is the context rot of [post 05](hrn-005), measured in the benchmarks that [context failure modes](ctx-006) in *Context Engineering* reports.

A disk has none of these faults to the same degree. It is cheap, it is large, and it keeps what has been fully written when the process ends. So here is the rule for this post: **the window is for what the model needs to think about *now*; disk is for everything else.**

---

## 2. The filesystem as scratchpad and inter-step bus

What goes under the bed, and what into the boxes? Three kinds of state belong on disk.

**Plans.** The agent writes a `plan.md` early and reads it again as it works. Manus, an agent product, rewrites a `todo.md` after each step, and the reason is attention: "By constantly rewriting the todo list, Manus is reciting its objectives into the end of the context. This pushes the global plan into the model's recent attention span, avoiding 'lost-in-the-middle' issues and reducing goal misalignment" ([Ji, Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus), 18 July 2025). That is why the file is rewritten and not only extended.

> **Watch out.** Reciting has a price. Three months later, after a webinar with Ji, Lance Martin reported that about a third of all actions had gone into updating that list. The team moved planning to a separate agent ([Martin](https://rlancemartin.github.io/2025/10/15/manus/), October 2025). Update the plan when a step is finished, and not on every turn.

**Large tool output.** A build prints two thousand lines. The harness writes them to `scratch/build.log` and gives the model a **pointer**: "wrote 2,000 lines to scratch/build.log; grep it for errors." This is called **offloading**. Manus asks that it be *restorable*: "the content of a web page can be dropped from the context as long as the URL is preserved, and a document's contents can be omitted if its path remains available in the sandbox". Without a way back, you have not offloaded the text. You have thrown it away.

**Artefacts.** The product itself, such as generated code, a report or an `output.json`, lives on disk. The window holds its name.

Manus calls the file system "the ultimate context": "unlimited in size, persistent by nature, and directly operable by the agent itself". Seen that way, the window is only a small, expensive desk in front of a large cupboard, and the harness decides what comes out.

Files also connect the steps of a job, which is what we call an **inter-step bus**. Step one writes `parsed.json` and step five reads it, and nothing has to travel through the prompt in between. It works between agents too: sub-agents can share a directory ([post 16](hrn-016)), and agents without a leader can claim tasks through files ([post 17](hrn-017)).

> **Watch out.** Look at where the pointer points. If the log goes to a temporary directory that is emptied at the reset, the next session searches a path that is gone and runs the whole build again.

---

## 3. What moving state to disk is worth

A result that arrives in iteration 3 is first sent to the model in request 4, and then again with every request up to the end of the run.

> **Predict first.** A run has 12 iterations. A file listing of 4,000 tokens arrives in iteration 1, and a log of 20,000 tokens in iteration 10. Both stay in the window. Which adds more input tokens to the run?
>
> - **A.** The listing.
> - **B.** The log, because it is five times as large.
> - **C.** Neither, because each is read once.

<details>
<summary>Check your prediction</summary>

**A.** The listing travels on requests 2 to 12, eleven times: 44,000 tokens. The log travels on requests 11 and 12 only: 40,000. Size matters, and so does the number of turns that are still to come. C would be true if the harness did not send the history again.

</details>

Now the build log. It has 2,000 lines of 50 characters, so 100,000 characters. With the rough rule of four characters to a token, that is about 25,000 tokens. It arrives in iteration 3 of 12, so nine requests carry it. [`offload_cost.py`](codebox) prices both choices at 3 dollars per million input tokens, the Claude Sonnet 4.6 rate of [post 03](hrn-003), without caching:

| | Tokens | Requests | Carried through the run | Price |
|---|---|---|---|---|
| Log in the window | 25,000 | 9 | $25{,}000 \times 9 = 225{,}000$ | 0.675 dollars |
| Pointer in the window | 15 | 9 | $15 \times 9 = 135$ | 0.0004 dollars |

<details>
<summary>Show the script's output</summary>

```text
log: 2,000 lines, 100,000 characters, about 25,000 tokens; pointer: 59 characters, about 15 tokens
                        tokens  requests   carried   at $3/M
left in the window      25,000         9   225,000    0.6750
offloaded, pointer          15         9       135    0.0004
ratio: 1,667 to 1
```

</details>

The dollars change with the model, and a discount for cached history makes both rows cheaper ([post 23](hrn-023), and [the economics of context](ctx-005) in *Context Engineering*). The ratio, about 1,700 to 1, is just the size of the log over the size of the pointer.

That is the best case, in which the model never needs the log. Each time it does look, it spends a turn, and the lines that it reads go into the window. Searching for the errors costs little. Reading the whole file back gives the saving away. Manus keeps the newest results in full, to guide the next decision, and swaps the older ones for a path (Martin, 2025).

> **Tip.** Offload early what the model will only search, such as logs. A few thousand characters are already worth a pointer while many turns are left. By the time the window feels tight, you have paid for the log on every turn since it came.

---

## 4. Git turns state into something reversible

Files survive a crash. They also survive a mistake, faithfully. An agent that edits ten files and ruins three has written the ruins to disk.

**Git**, the version control system, adds the way back. In Addy Osmani's words, it gives you "versioning for free, so the agent can track progress, roll back errors, and branch experiments" ([Osmani](https://addyosmani.com/blog/agent-harness-engineering/), 19 April 2026). We build the middle one.

The pattern is **checkpoint after each verified step; revert on error.** A **checkpoint** is a commit that we may want to return to, and *verified* means that something other than the model has looked: the tests ran and passed ([post 11](hrn-011)). If the model's word is enough, you will one day roll back, with great care, to a tree that was already broken.

> **Predict first.** After a checkpoint, a risky step edits `src/parse.py` and creates a new file, `src/debris.py`. The tests fail. You run `git reset --hard` to go back to the checkpoint, and nothing else. What is left of the bad step?
>
> - **A.** Nothing.
> - **B.** The new file.
> - **C.** The edit in `src/parse.py`.

<details>
<summary>Check your prediction</summary>

**B.** The reset restores the files that git tracks. Nobody has added `src/debris.py` to git, so it is **untracked**, and the reset leaves it alone. If the test runner collects every file in `src/`, your "clean" tree can go on failing.

</details>

So a rollback needs two commands. Here is the pair of functions from [`git_checkpoint.py`](codebox):

```python
PATHS = ["src/", "tests/"]          # the only paths a checkpoint may stage

def _git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)

def checkpoint(cwd, label: str) -> str:
    """Commit the current state as a point the agent can return to."""
    r = _git("add", "-A", "--", *PATHS, cwd=cwd)  # fails if a path is missing
    if not r.returncode:
        r = _git("commit", "-m", f"checkpoint: {label}", "--allow-empty", cwd=cwd)
    if r.returncode:
        raise RuntimeError(f"checkpoint failed: {r.stderr.strip()}")
    return _git("rev-parse", "HEAD", cwd=cwd).stdout.strip()

def rollback(cwd, ref: str) -> None:
    """Discard tracked changes since `ref`, then drop the debris the step left."""
    for args in (("reset", "--hard", ref), ("clean", "-fd", "--", *PATHS)):
        r = _git(*args, cwd=cwd)
        if r.returncode:
            raise RuntimeError(f"rollback failed: {r.stderr.strip()}")
```

`HEAD` is git's name for the commit you are on, and `rev-parse` prints its hash. The script lets a risky step fail in a small repository (it only pretends that tests have run), where a log in an ignored folder and a colleague's untracked `notes.md` lie around as well. Then it rolls back. At the end it tries a checkpoint that cannot succeed, because a crashed process has left behind the lock file that git creates while it works.

![Checkpoint 240d0e4 with tests green, a risky step with tests red, and a reset back to 240d0e4; what the rollback did to four paths, src/parse.py restored, src/debris.py removed, scratch/build.log and notes.md kept; and a checkpoint that fails on an index lock while rev-parse HEAD still answers 240d0e4.](diagrams/02-checkpoint-rollback.svg)

*Above, a rollback: the code is as it was, and the log and the colleague's untracked note are still there. Below, in red, a checkpoint that fails and says so.*

<details>
<summary>Show the script's output</summary>

```text
checkpoint 240d0e4  tests green
risky step: tests red, roll back
HEAD 240d0e4  src/parse.py: return line.split(',')
src/debris.py      removed  untracked, under src/
scratch/build.log  kept     ignored
notes.md           kept     untracked, outside the paths
checkpoint failed: fatal: Unable to create '.git/index.lock': File exists.
rev-parse HEAD still answers 240d0e4: unchecked, the loop would trust the old checkpoint
```

</details>

Three details in this code separate a rollback from a trap.

**It checks every return code.** A commit can fail for ordinary reasons: a fresh container without a `user.email`, a hook that rejects the change ([post 13](hrn-013)), a leftover lock, or a folder in `PATHS` that does not exist yet. Without the check, the function would still hand back a hash, because `HEAD` always has an answer: the *previous* commit. The loop would believe that its work was safe. The general rule is to verify the effect, and not to infer it from the absence of an error.

**It filters what goes in.** A bare `git add -A` takes everything that lies around, including offloaded logs and a developer's `.env`. So the function stages only the paths that the step was allowed to touch, and a `.gitignore` covers the scratch folder. What somebody has staged *before* still goes into the commit. A secret in a committed log stays in the history, which makes this a question of permissions as well ([post 14](hrn-014)).

**It limits the clean.** `git clean -fd` removes untracked files, and with the paths it stays inside `src/` and `tests/`. Without them, it would also delete your colleague's `notes.md`, and a `.env` that nobody has listed in `.gitignore`. It spares ignored files unless you add `-x`.

> **Watch out.** The reset has no such limit. `git reset --hard` discards uncommitted changes in *every* tracked file of the repository, your colleague's too, and git cannot bring them back. The clean also takes a new file that a colleague has just put into `src/`. So never run this pair in a folder that somebody else is working in. Give the agent a **worktree**, a second working copy of the repository, where all the debris is its own ([post 17](hrn-017)). Aider goes another way and first commits what it finds (Section 5).

Roll back the files, and keep the lesson. "Erasing failure removes evidence," writes Ji, and he advises leaving the wrong turns in the context. If the failed test report disappears together with the edit, the model may well make the same edit again.

### Who presses the button?

You can ask the model to commit after each step, or let code do it. A request in a prompt can be forgotten in a long run. A call in the loop, right after the check has passed, or a hook ([post 13](hrn-013)) does not depend on the model's memory.

Neither is airtight. An agent with a shell can also run `git reset`, or delete `.git`. And no commit brings back an email that has been sent or a row that has gone from a remote database.

> **Tip.** Many small checkpoints are good for rollback and tiresome in review. Keep them on a branch of their own, and squash them into one commit before you merge.

Osmani's third point, branching, turns the undo into an experiment. Give each of two attempts a branch, check both, and keep the better one.

---

## 5. What shipping harnesses actually checkpoint

Several tools have something called a checkpoint. What is in it differs a great deal, so here are four, as their documentation described them on 23 December 2026.

**Aider commits.** "Whenever aider edits a file, it commits those changes with a descriptive commit message", and `/undo` discards the last change (["Git integration"](https://aider.chat/docs/git.html)). A smaller model, the `--weak-model`, writes the message. If a file holds your own uncommitted changes, aider commits those first, so that you do not lose them. These are commits after each *edit*, so they are points to undo to, and not proof that anything works.

**Claude Code keeps an edit journal.** Each prompt that starts a turn is a checkpoint, and the tool copies a file before its Write, Edit or NotebookEdit tool changes it. `/rewind` restores the files, the conversation, or both (["Checkpointing"](https://code.claude.com/docs/en/checkpointing)). In a file that Claude has edited, that can discard your own later edits as well. The Claude Agent SDK (software development kit) offers the same journal for files, and you have to switch it on (["Rewind file changes with checkpointing"](https://code.claude.com/docs/en/agent-sdk/file-checkpointing)).

**Codex leaves it to you.** The page for OpenAI's command-line tool advises: "Create Git checkpoints before and after a task so you can revert changes" (["Codex CLI"](https://learn.chatgpt.com/docs/codex/cli)).

**LangGraph saves the program's state.** Its *checkpointer* stores "a snapshot of graph state at each super-step", which is one round of the steps in a workflow (["Checkpointers"](https://docs.langchain.com/oss/python/langgraph/checkpointers)). A run can then resume or go back. A file that a step wrote to disk is not in the snapshot, unless you put its contents into the state.

> **Find the mistake.** "Claude Code makes a checkpoint at every prompt," says a colleague. "So I let it change all 300 configuration files with one `sed -i` command in the shell. If it goes wrong, I use `/rewind`." What did the colleague miss?

<details>
<summary>Show the mistake</summary>

**The journal sees the editing tools and not the shell.** A file that only a shell command has changed is not tracked, and the rewind leaves it as it is. Shell changes are undone only in files that Claude had already edited with its own tools in that conversation. For the other files the documentation points to version control. A commit before the command would have covered all 300, as long as git tracks them.

</details>

| Mechanism | Covers | Misses | You can return to | Cost while all goes well |
|---|---|---|---|---|
| Git commit per verified step | changes in the paths it stages, whatever made them | ignored files, other paths, everything outside the repository | any commit that is still there | a commit per step, and squashing |
| Edit journal | files that the harness edited itself | files changed only by the shell, most edits by subagents, directories created, moved or deleted | a prompt in this session, among the last 100 in Claude Code | close to nothing |
| No checkpoint | nothing | everything | nowhere | nothing, until the first bad step |

An agent with a shell ([post 06](hrn-006)) changes files in ways that a journal does not see: a code generator, an installation, one line of `sed`. That is the strongest argument for git. The journal is quicker for a small undo, and leaves no commits behind. You can use both.

Anthropic's harness for long-running agents asks the model "to commit its progress to git with descriptive commit messages and to write summaries of its progress in a progress file". "This allowed the model to use git to revert bad code changes and recover working states of the code base" ([Justin Young](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), 26 November 2025). Note the word *asks*: this rule lives in a prompt. And note the second file, the note on top of the puzzle box.

---

## 6. Handoff files: state that outlives the window

Some jobs do not fit into one window. For these, Osmani describes "full context resets, where the harness tears the session down and rebuilds it from a compact hand-off file". Whether your model needs planned resets is something to test ([post 05](hrn-005)). A crash resets the window without asking.

A **handoff file** is that note, with a fixed shape. It is plain Markdown, so that you can read and correct it too. (For a list that the model must not rewrite, Anthropic preferred JSON, see [post 05](hrn-005).)

```markdown
# Handoff

## Spec
Parse the vendor comma-separated export into `rows.json`, one object per line item.

## Done
Header detection and type coercion. 5 of 7 tests green.

## Next
Run `pytest tests/test_rows.py`; fix `test_multiline_quoted` and
`test_negative_amounts`. Leave the header code alone.

## State
branch `feat/csv-parser`, last checkpoint `a41c9f2`, 5/7 tests green.
```

Each field has a job:

- **Spec is the goal and not the story.** It stays the same across resets. If it shifts a little each time, the loop is chasing a moving target ([post 18](hrn-018)).
- **Done lists what has been verified,** with a number.
- **Next is an instruction that somebody can carry out** without knowing anything else. "Continue the parser" means nothing to a session that never saw the parser.
- **State can be checked.** A branch, the hash of the last checkpoint and a test count let the next session compare the note with the files.

**Rewrite the file each time.** If you keep adding to it, the next session begins its day by reading a diary.

**Write it at the checkpoint, before the risky step.** At the end, the window may be nearly full, and the author is at its least reliable. And if the risky step never returns, there is no end.

### A session dies

[`handoff.py`](codebox) plays this through, with a pretended kill and no real tests. Session 1 finishes two of four steps, takes checkpoint `3db0e43` and writes the handoff. Then it commits a third step that nobody has checked, as `050bacd`, and is killed. Session 2 gets the directory and nothing else.

> **Predict first.** Session 2 reads "last checkpoint `3db0e43`", but `HEAD` is `050bacd`. What should it do?
>
> - **A.** Go on from `050bacd`, because it is the newer state.
> - **B.** Start the whole job again, because the note is wrong.
> - **C.** Go back to `3db0e43` and do step 3 again.

<details>
<summary>Check your prediction</summary>

**C.** The mismatch says that something was committed after the last verified checkpoint. Perhaps it is good. Nobody checked, and here the step is in fact broken. B throws away two verified steps. If a person could have made the newer commit, stop and report the mismatch before you discard anything.

</details>

![Two sessions split by a context reset. Session 1 checkpoints 3db0e43, writes handoff.md, commits 050bacd unverified and is killed. Session 2 reads handoff.md, finds HEAD 050bacd against the named 3db0e43, rolls back, and resumes at step 3. Between them, handoff.md on disk with Spec, Done, Next and State.](diagrams/03-handoff-lifecycle.svg)

*State caught the unchecked commit, and Next put the new session on step 3 instead of step 1.*

<details>
<summary>Show the script's output</summary>

```text
session 1: checkpoint 3db0e43 after 2 of 4 steps, handoff written
session 1: committed 050bacd on its own say-so, then killed
session 2: handoff names 3db0e43, HEAD is 050bacd
session 2: tree does not match the handoff; rolled back to 3db0e43
session 2: resumes at step 3, multiline quoted fields
session 2: checkpoint 4a5e5bd, 4 of 4 steps, broken step left in the tree: False
```

</details>

> **Good to know.** In this script, git does not track the handoff, and it lies outside the cleaned paths, so a rollback leaves it alone. If you commit it together with the code, `git reset --hard` brings back the old note as well, and you have to write it again.

The habit reaches beyond code. Anthropic calls it **structured note-taking**, "where the agent regularly writes notes persisted to memory outside of the context window". Of its agent that plays Pokémon it says: "After context resets, the agent reads its own notes and continues multi-hour training sequences or dungeon explorations" (["Effective context engineering for AI agents"](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), 29 September 2025).

A very long job then becomes a cycle: read the note in a fresh window, do a piece of work, rewrite the note, reset. [Post 09](hrn-009) decides when to reset, and [post 18](hrn-018) builds the cycle, known as a **Ralph loop**.

---

## 7. Writing to disk is not the same as having written

Everything now hangs on one small file. What if the process dies while it is writing it?

The obvious line is `Path("handoff.md").write_text(...)`. It empties the file first and then writes the new text. If the process is killed in between, half a file remains, and nothing about it says "half".

The repair is to write the new text into a temporary file and then rename that over the old one. POSIX, the standard that Linux and macOS follow, demands that such a rename be **atomic**: whoever opens the name gets the whole old file or the whole new one ([IEEE and The Open Group](https://pubs.opengroup.org/onlinepubs/9799919799/functions/rename.html), 2024). In Python this is `os.replace`:

```python
def write_atomic(path: Path, text: str) -> None:
    """Replace `path` in one step, so a reader never sees a half-written file."""
    tmp = path.with_suffix(path.suffix + ".tmp")   # same directory, same filesystem
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)                          # atomic within one filesystem
    if path.read_text(encoding="utf-8") != text:   # confirm the effect, do not infer it
        raise OSError(f"{path} does not hold what was written")
```

At its end, [`handoff.py`](codebox) imitates a kill during a rewrite of a 60-character note. It interrupts a plain write half-way, and the atomic one just before the rename:

```text
plain write killed:  30 of 60 characters, a torn file
atomic write killed: 60 of 60 characters, the old file whole: True
```

> **Watch out.** The temporary file belongs in the same directory as its target. A rename works only within one filesystem, and the system's temporary folder is often on another. On Linux you then get `OSError: [Errno 18] Invalid cross-device link`. Copying and deleting instead makes the error go away, and the protection too.

On Windows, `os.replace` also replaces an existing file. The promise is weaker there: Python's documentation calls atomicity [a POSIX requirement](https://docs.python.org/3/library/os.html#os.replace), and Microsoft's page for [the system call](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw) does not mention it. The replacement can also fail. In our test on Windows 10 it raised a `PermissionError` while another handle had the target open. The old file is then intact, so wait and try again.

> **Find the mistake.** "We read the file back after every write, and it always matches," says a report. "So the handoff survives a power cut." What is wrong?

<details>
<summary>Show the mistake</summary>

**The read may never have touched the disk.** The operating system keeps fresh writes in memory for a while, and it answers your read from there. The comparison shows that the right text arrived in the file as programs see it. For a power cut, call `os.fsync` on the temporary file before the rename, which asks the system to push it to the device. On Linux the directory needs an `fsync` of its own, [says the manual](https://man7.org/linux/man-pages/man2/fsync.2.html), or the new name may be lost. The post's sketch leaves both out.

</details>

The reading side needs one decision as well. `read_handoff` in the script returns `None` when there is no file. An empty file gives an empty text. The first means "start fresh", and the second means "something went wrong".

<details>
<summary>Show the functions that write and read the handoff</summary>

```python
def write_handoff(cwd, *, spec, done, next_up, state) -> None:
    write_atomic(Path(cwd, "handoff.md"),
                 f"# Handoff\n\n## Spec\n{spec}\n\n## Done\n{done}\n\n"
                 f"## Next\n{next_up}\n\n## State\n{state}\n")

def read_handoff(cwd):
    """The handoff, or None when there is none: the caller must tell those apart."""
    path = Path(cwd, "handoff.md")
    return path.read_text(encoding="utf-8") if path.exists() else None
```

</details>

Use the atomic write for every file that the loop rewrites in place, such as `plan.md`, `todo.md` or an entry on a task board. [Post 17](hrn-017) uses the same rename to move a claimed task.

---

## 8. Flat file, database, or index

Sooner or later somebody proposes a database. Four questions settle it, and the size of the data is not among them. ([Long context against RAG](ctx-025) in *Context Engineering* uses the same kind of test.)

1. **Is it read whole, or queried?** A plan is read from top to bottom. "Order 4471" or "the three past tickets most like this one" is a query. Whole reads want a file; queries want an index.
2. **Does more than one writer touch it?** Two agents that each read, change and rewrite the same file lose each other's work, and an atomic rename does not help. It protects a file from a crash and not from a colleague.
3. **Must it survive a partial write?** Then it needs the rename from Section 7, or a store with real **transactions**, changes that happen completely or not at all.
4. **Does a person have to review the changes?** Git shows what changed in a text file, line by line. A binary file tells the reviewer only that it is different.

| | Flat file (`plan.md`, `handoff.md`) | SQLite (one file, transactions) | Index or vector store |
|---|---|---|---|
| Access pattern | read whole | queried over structured rows | queried by similarity |
| Concurrent writers | one; more needs one file per writer | several, who take turns | often many; ask the product |
| Partial-write safety | needs the atomic rename | transactional | the service's own guarantee |
| Can a person review a change? | yes, under git | no, though a text dump helps | no |
| Dependency | none | one embedded library | usually a service to run and keep in sync |
| Reach for it when | most harness state: plans, handoffs, artefacts | queries and counts over many records | retrieval over a corpus too large to read whole |

Stay in the first column for as long as you can. The middle one is easy to overlook: SQLite is still a single file on your disk, with real queries. It lets one writer in at a time, and the others wait, usually for milliseconds ([SQLite](https://www.sqlite.org/whentouse.html)). Keep that file on a local disk and not on a network drive. The third column belongs to retrieval-augmented generation (RAG) and memory systems, and *Context Engineering* covers both ([RAG in depth](ctx-011), [memory systems](ctx-016)).

> **Tip.** Two agents and one file do not always call for a database. [Post 17](hrn-017) gives each task a file of its own, and an agent claims it by creating a marker that only one of them can create.

---

## 9. Where state belongs

![Five places for state side by side: the window, for what is needed this turn and every turn; then, on disk, files for plans, output, artefacts and the handoff, git for checkpoints, SQLite for queried rows, an index for retrieval over a large corpus. Below, the two mirror-image mistakes of placement.](diagrams/04-where-state-belongs.svg)

*Ask first when the state is needed. If the answer is not "on every turn", ask how it is read.*

Notice that neither size nor importance decides about the window. Your guests' allergies stay in your head all evening, although they are only one line. The 2,400 loose pieces do not. There are two ways to get this wrong:

- **In the window, and better on disk.** A log pasted into the conversation, or a plan that exists only there. It is paid for on every turn and gone at the reset.
- **On disk, and better in the window.** Every little fact goes into a file, and the agent spends its turns opening files. If the model needs it *this turn and every turn*, it belongs in the prompt.

> **Watch out.** A `notes.md` that only ever grows is the first mistake in disguise. If the agent reads all 2,000 lines on every turn, the file is on disk and the bill is that of the window. Files need tidying too, and [post 09](hrn-009) has the methods.

---

## 10. Make it run

The three scripts are in the [code panel](codebox). They need only Python and git, and they work in temporary directories. In [`handoff.py`](codebox), watch the last lines of session 2: a session that remembers nothing finishes a job that another one began.

## Case file: the word for woodlouse

The office below is invented, and so are its numbers. The rules come from this post.

You run the office of a dialect dictionary. In the 1950s, village schoolteachers wrote down local words on 31,000 paper slips, and forty of them are about the woodlouse. An agent works through photographs of the slips at night, drawer by drawer, and writes one entry file for each. The Spec has one firm sentence: spell each word exactly as the teacher did.

On Wednesday morning the session is dead. This is what you find:

- **`handoff.md`** stops in the middle of a word. Its last lines are "Next: drawer G, from slip 301. Leave the wo". There is no State field.
- **Git:** the last commit is from 02:10, "checkpoint: drawers A to F, 2,310 entries, check passed".
- **The entries folder:** 300 newer files from drawer G, all untracked.

> **Case question 1.** You start a fresh session. What does it do with the handoff?
>
> - **A.** It follows it, because Next can still be read: drawer G, slip 301.
> - **B.** It ignores the night's work and starts with drawer A.
> - **C.** It treats the file as damaged, takes the position from the last checkpoint, and asks you about the broken sentence.

<details>
<summary>Check your answer</summary>

**C.** "Leave the wo" is the beginning of an instruction, and nobody in the new session can know how it ends. The note also counts 300 entries that no checkpoint covers. The commit tells you what was finished and checked, and it does not depend on the torn file. B throws away 2,310 entries that the checkpoint vouches for. That the file breaks off suggests a plain write that was killed.

</details>

> **Case question 2.** The check looks at form: slip number, village, part of speech. All 300 new entries pass. You read ten of them beside their slips, and in three the agent has modernised the spelling. What now?
>
> - **A.** Commit all 300, because the check has passed them.
> - **B.** Go back to the checkpoint, add the spelling to the check, and do drawer G again.
> - **C.** Correct the three and keep the other 297.

<details>
<summary>Check your answer</summary>

**B.** Three out of ten in a small sample means that there are probably many more. C repairs those that you happened to read. The files are untracked, so `git reset --hard` alone would leave all 300 where they are, and you also need a clean that is limited to the entries folder. Write down what went wrong before you delete anything, for the next session to read.

</details>

> **Case question 3.** Next month three agents will work at the same time. Editors want to search all entries by village, and they review every change before it goes in. Where should the entries live?
>
> - **A.** In one text file per slip, with a SQLite database built from the files for searching.
> - **B.** In one large `entries.md`, which each agent reads, extends and replaces atomically.
> - **C.** In a vector store, because 31,000 slips are too many for files.

<details>
<summary>Check your answer</summary>

**A.** If each slip belongs to one agent, no file has two writers, and git shows the editors every changed line. The database answers the searches, and you can rebuild it from the files at any time. With B, the agents overwrite each other's entries, however atomic the rename is. "Which entries come from this village?" is an exact query, so C solves a problem that nobody has.

</details>

<details>
<summary>Close the case</summary>

You find the rest of the sentence in the log of the night: "Leave the words in pencil, a second collector wrote them." Drawer G starts again from the checkpoint, with that line in the new handoff, which is now replaced atomically. The check compares the spelling of a sample from each drawer with a person's reading of the slips.

The old check also passed drawers A to F, and it never looked at spelling. So you read a sample of those as well before anybody quotes them. A checkpoint is as good as the check in front of it.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Leaving a large tool result in the window, or a pointer to a file that will be gone.
2. Taking a checkpoint on the model's word, or not looking whether the commit succeeded.
3. Rolling back with `git reset --hard` alone, or in a folder where somebody else is working.
4. Trusting a tool's "checkpoint" without asking what is in it.
5. Following a handoff without comparing its State with the files.
6. Rewriting that file in place, or taking an atomic rename for protection against a second writer.

---

## Further reading

- Addy Osmani, ["Agent Harness Engineering"](https://addyosmani.com/blog/agent-harness-engineering/) (19 April 2026): the filesystem as workspace, git as versioning for free, resets from a hand-off file.
- Yichao "Peak" Ji, ["Context Engineering for AI Agents: Lessons from Building Manus"](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus) (Manus, 18 July 2025): the file system as context, restorable compression, `todo.md`, and why failures should stay visible.
- Lance Martin, ["Context Engineering in Manus"](https://rlancemartin.github.io/2025/10/15/manus/) (October 2025): what the `todo.md` cost, and what replaced it.
- Anthropic, ["Effective context engineering for AI agents"](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) (29 September 2025), and Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 26 November 2025): note-taking across resets, and git with a progress file.
- Aider, ["Git integration"](https://aider.chat/docs/git.html), and Anthropic, ["Rewind file changes with checkpointing"](https://code.claude.com/docs/en/agent-sdk/file-checkpointing) (both consulted December 2026): commits against an edit journal, with the journal's limits listed.
- IEEE and The Open Group, ["rename"](https://pubs.opengroup.org/onlinepubs/9799919799/functions/rename.html) (POSIX, 2024 edition): the promise that the atomic write rests on.
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a reading list with a section on memory and state.
- [Write strategies](ctx-008) and [long context against RAG](ctx-025) in *Context Engineering*: scratchpads and plan files, and the four-question test that Section 8 borrows.

## What to read next

- **[Post 09 - Context management inside the loop: compaction, offloading, resets](hrn-009):** how to keep the window small while the loop runs, with the disk and the handoff file from this post.
- **[Post 10 - Continual learning and the ratchet: every mistake becomes a rule](hrn-010):** state that lasts across tasks, in a memory file that turns failures into rules.
