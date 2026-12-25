# 17 - Parallel agents on a shared repo: worktrees and task-claiming

> **TL;DR.** Sixteen agents can work on one codebase without anybody in charge, if each of them can say "this task is mine" and be the only one who says so. In this post we build that sentence out of files, and find that the obvious way to do it can fail. Then we ask what happens when the owner of a task goes silent, and what happens when two pieces of good work meet. One problem has no cure at all, so we make it harmless.

![A task board of three directories drawn as state, open, claimed and done, beside the .claims token directory. Three agents act on it with no coordinator: ada and linus hold tasks, and grace claims task-6 by an exclusive create of its token and then a rename; any other agent creating that token gets FileExistsError.](diagrams/01-shared-repo-swarm.svg)

*The board that we build. Creating the token decides who owns a task. The rename behind it makes the owner readable.*

<details>
<summary>In a hurry? The whole post in one minute</summary>

Reading the full post? Leave this closed, because it gives away the answers.

- **Claim with an exclusive create.** Only one agent can create a given file. A rename looks as good, and on Windows it gave one task to two agents.
- **Give each claim a time limit.** Otherwise a dead agent keeps its task for ever. After three failed attempts, a person looks at the task.
- **A worktree separates files, and not much else.** Branches, the stash, settings, hooks, network and credentials stay shared.
- **Test the merged result.** Two green branches can make a broken whole, and git does not notice.
- **The gate sets the speed.** With 30-minute tasks and an 8-minute gate, the fifth agent adds nothing.
- **A task can run twice although nobody broke a rule.** A silent agent may be slow and not dead. Make the second run harmless.

**Have ten minutes?** Read [Section 2](#2-task-claiming-via-files) for the claim, [Section 7](#7-merge-and-conflict-handling) for the gate, and [Section 9](#9-at-least-once-execution-not-exactly-once) for the task that runs twice.

</details>

> **Before you start.**
>
> **Prerequisites:** [Post 16 - Multi-agent orchestration: topologies, and when not to](hrn-016), the topologies, the swarm among them, and when a second agent pays for itself.
>
> **Safe to skip?** You can skip this post if you can already claim work through the filesystem without a double claim, give each agent its own working copy, and make a task that runs twice harmless.
>
> **After reading, you will be able to:**
>
> - Implement task-claiming by exclusive file creation, and test the exactly-once claim with concurrent threads rather than a single-threaded suite.
> - Add leases, reclaim and quarantine to a task board, releasing the claim token so that a reclaimed task can be claimed again.
> - Isolate each agent's edits in a git worktree, and choose between worktrees, clones and containers by where the agents run and what they execute.
> - Gate every merge on the candidate merged result, and size a swarm against the merge gate's ceiling of T/G agents.
> - Design for at-least-once execution with idempotent tasks, a deduplicating gate and a fencing token, since a lease cannot tell a crashed agent from a slow one.

---

## 1. The shared-repo pattern

Eight friends, one long table, and everybody brings something. At half past six there are seven potato salads on it, one of them with raisins, and a packet of napkins. There is no bread. Nobody was careless. Each of them thought that somebody else would do the bread, and none of them asked.

The next year a list hangs on the kitchen door, with a pen on a string. It has one line for each dish, and you write your name on a line before you cook. There is still no host who gives out the dishes.

That list is the subject of this post. A **swarm** is a group of equal agents without a lead ([post 16](hrn-016)). Ours work on one codebase at the same time, and the kitchen door is the repository.

Does it work? Nicholas Carlini of Anthropic let a swarm write a C compiler and described the run ([5 February 2026](https://www.anthropic.com/engineering/building-c-compiler)):

- 16 agents on Claude Opus 4.6 worked for two weeks, in nearly 2,000 sessions of Claude Code.
- They read 2 billion tokens and wrote 140 million, for "a total cost just under $20,000".
- The result is 100,000 lines of Rust. It builds a bootable Linux 6.9 on x86, ARM and RISC-V, and has "a 99% pass rate on most compiler test suites including the GCC torture test suite".

The article is just as clear about the limits. On x86, one early boot phase goes to GCC, the GNU Compiler Collection, and the demo also used GCC's assembler and linker. The compiled programs are less efficient than GCC's with all optimisations off. And towards the end, "New features and bugfixes frequently broke existing functionality". This is the author's own account of one project, without a single agent for comparison, so we grade it as *reported* ([post 04](hrn-004)).

Who was in charge? "I don't use an orchestration agent. Instead, I leave it up to each Claude agent to decide how to act." An agent takes a task by writing a small text file into the folder `current_tasks/`. If two reach for the same task, git "forces the second agent to pick a different one". Each works in its own container, on its own copy of the repository.

So two questions have answers made of files. *Who does what?* Whoever has claimed the task. *Who edits where?* Each in a copy of their own. Two more questions are waiting: what if somebody signs up and never comes, and what if the dishes do not go together?

---

## 2. Task-claiming via files

Our **task board** is a folder with three folders in it, `open/`, `claimed/` and `done/`. Each task is a file that moves from one to the next. Taking a task is called **claiming** it.

The difficulty lies in one instant. Two agents look at the board, both see that task-6 is free, and both reach for it. "Look first, then take" cannot work, because the other agent fits between the looking and the taking. We need a single operation that only one of them can win.

The filesystem has one, the **exclusive create**: "create this file, and fail if it exists". In Python it is `os.open` with the flags `O_CREAT | O_EXCL`. One caller succeeds, and every other gets a `FileExistsError`. POSIX, the standard that Linux and macOS follow, demands that the check and the creation "shall be atomic with respect to other threads executing open() naming the same filename in the same directory with O_EXCL and O_CREAT set" ([IEEE and The Open Group](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html), 2024). Atomic means that nothing fits in between. On Windows, the same flags become [`CREATE_NEW`](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew), which also fails if the file is there.

So an agent first creates an empty file, the **token**, in a folder `.claims/`. The token is named after the task, so that both agents reach for the same name. Whoever creates it owns the task, and only then moves the task file. This is the heart of [`task_board.py`](codebox), from the small project that belongs to this post:

```python
        for name in self.open_tasks():
            src = self.root / "open" / name
            dst = self.root / "claimed" / f"{name}.{agent}"
            token = self.root / _LOCKS / name
            try:
                fd = os.open(token, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                continue  # another agent holds this task; try the next one
            os.close(fd)
            try:
                os.rename(src, dst)
            except OSError:
                # Nobody else can be mid-claim on this task, because nobody else
                # holds the token, so releasing it is safe and keeps the task
                # claimable if it reappears.
                token.unlink(missing_ok=True)
                continue
            return name
        return None
```

Do not copy it yet, because this section and Section 4 show what is still missing. `_LOCKS` is the folder `.claims`, and the pen on the string is one line, the `os.open`.

> **Good to know.** Folders did the work of locks long before agents. Daniel J. Bernstein's [maildir](https://cr.yp.to/proto/maildir.html) (c. 1995) stores email with "no locks", because each message gets "a unique name" and no two deliveries ever meet. Our board uses the same idea the other way round. It gives each task one name, so that two claimers *do* meet.

### Why the rename alone was not enough

Why the extra file? Moving `task-6` to `claimed/task-6.ada` looks like a claim already. After the first move the file is gone, so the second move should fail. The first version of this board was built that way.

[`rename_race.py`](codebox) lets eight threads empty a board of 400 tasks, all starting at the same instant. On our Windows computer, one task went to two agents in 8 of 8 runs. The repair looked obvious: after the rename, check that the file has arrived and that the old one is gone.

> **Predict first.** We ran the repaired version 20 times. In how many runs did two agents still get the same task?
>
> - **A.** In none, because the check sees who really has the file.
> - **B.** In some of them.
> - **C.** In all 20, because the check changes nothing.

<details>
<summary>Check your prediction</summary>

**B.** It was 5 of 20 in the run printed below. Other runs of the same script gave 1, 11 and 17. The check looks at a moment that is already over, and another rename can still change what it saw. It made the gap narrower and did not close it.

</details>

```text
platform: Windows; 400 tasks, 8 threads per run
rename and trust: runs with a double claim: 8 of 8; files in claimed/ per run: [400]
rename and check: runs with a double claim: 5 of 20; files in claimed/ per run: [400]
```

Look at the last column. There are always exactly 400 files, so for each doubled task both renames reported success and only one name survived. The folder looks perfect, and two agents are at work on one task.

On Linux (the ext4 filesystem, under Windows' WSL) the same script found 0 of 8 and 0 of 20. There the second rename finds nothing to move and fails. So what a rename does here depends on the system. The exclusive create is specified to have one winner on both. **Ask the filesystem for exclusivity, and do not check afterwards whether you happened to get it.** With the token, eight trials of the same race gave no double claim ([`claim_race.py`](codebox)).

> **Tip.** All the tests that first came with this board passed, because each used one thread, and one thread cannot race with itself. Today, one of the project's tests starts eight threads behind a **barrier**, a gate that lets them all go at once. Only that one could have found the bug.

### Four details that hold the guarantee

**One board, on one filesystem.** A rename works only within one filesystem. Keep all four folders on one disk, and outside the worktrees of Section 5. A board that is committed to the repository exists once in each worktree, and each copy has a winner of its own.

**The name shows the owner.** `claimed/task-6.ada` tells everybody who has the task, and `complete()` refuses anybody else. Both names become part of a path, so the board refuses everything but small letters, digits, `-` and `_`. A task called `../../notes` would land outside the board, and a dot would confuse the cleaning code of Section 4, which splits the name at the last one.

**Catch the lost race, and nothing more.** Around the create, the code catches only `FileExistsError`, so a full disk is reported. Around the rename it catches every `OSError`, and that is too much. When we removed the folder `claimed/`, `claim` returned `None`, as if there were no work. A broken board then looks like a quiet day. In production, catch only `FileNotFoundError` there. On Windows, creating a token at the very moment when it is being deleted can also raise a `PermissionError`, about 3 times in 100 in our test. Wait and try again.

**An empty answer does not mean an empty board.** `None` says that others have taken every task that this agent *saw*. New ones may have come since. An agent should wait, look again, and stop only when the board stays empty. And because all agents read the list from the top, they all fight for the first task. Shuffling the list ends that.

> **Watch out.** On a network drive, the exclusive create is only as good as the protocol and the server. The Linux manual [promises it for NFS](https://man7.org/linux/man-pages/man2/open.2.html) from version 3 on. Even there, a drive that is mounted to give up after a while (`soft`) can report an error although the token was created. Try the race from two computers before you trust the drive.

---

## 3. The same primitive at two layers

What both agents need is a **compare-and-set**: "take this task, if nobody has taken it since I looked", in one step. On one filesystem, the exclusive create does that. On sixteen computers there is no common folder to create a file in.

Then git can do it. A push is rejected if the remote branch has moved on since you last fetched it. So each agent commits a lock file such as `current_tasks/parse_if_statement.txt` and pushes. Of two agents with the same task, one push arrives, and the other is refused. That agent pulls, sees the lock and picks another task. If the two had chosen *different* tasks, the second push is refused as well, and it goes through after a pull.

This is our reading of the compiler run, because the article does not spell out the git details. Its cycle is this: "Claude works on the task, then pulls from upstream, merges changes from other agents, pushes its changes, and removes the lock." What happens to the lock of an agent that dies, it does not say.

A local create needs no network, and everybody sees the result at once. A push takes a trip over the network, and an agent learns about the others only when it pulls. Its picture of the board is always a little old. The winner is decided just as firmly.

> **Good to know.** The experimental [agent teams](https://code.claude.com/docs/en/agent-teams) of Claude Code have a shared task list, from which a teammate can take the next free task by itself. The page warns that teammates sometimes forget to mark a task as completed, and that this holds up the tasks behind it (checked on 24 December 2026).

---

## 4. Leases, reclaim and quarantine

In the second year there is no bread again. This time there is a name on its line. It is your cousin's, and your cousin is at home with a fever.

Whatever a dead agent has claimed is neither open nor done, and nobody else will touch it. With every crash, the swarm loses a task without a sound.

The remedy is a claim that runs out, called a **lease**. The holder has to renew it, or the right expires. In 1989, Cary Gray and David Cheriton proposed leases for cached files. They write that failures (short of a component that lies) then "affect performance, not correctness, with their effect minimized by short leases" ([paper](https://doi.org/10.1145/74850.74870)). We will see in Section 9 what that takes when the lease is on a task.

On our board, the lease is the modification time of the claim file. A **sweeper**, a small program that runs now and then, moves every claim that is too old back to `open/`.

There is one trap: a rename keeps a file's old modification time. So the agent has to set the time itself with `os.utime` when it claims, and again to renew. It is best to do so before the rename, while the token already protects the task. Otherwise the sweeper can come by in between and see a very old claim. (Our script sets it afterwards, which is safe only because nothing there runs at the same time.)

### The task that nobody can do

A sweeper creates a new problem. If a task kills every agent that tries it, it comes back each time. That is the doom loop of [post 05](hrn-005), spread over the whole swarm. So we count the attempts, and after the third the task goes into a fourth folder, `quarantine/`, where a person looks at it. The project does not have this part. It is in [`leases.py`](codebox), with a simulated clock that starts at `EPOCH`, a lease of 900 seconds and three attempts:

```python
def reclaim_stale(root, now):
    """Return expired claims to open/; quarantine the ones that keep failing."""
    reclaimed = []
    for claim in sorted((root / "claimed").iterdir()):
        if EPOCH + now - claim.stat().st_mtime < LEASE_S:
            continue                                  # holder is still inside its lease
        task_id, _, agent = claim.name.rpartition(".")
        tally = root / "attempts" / task_id
        attempts = int(tally.read_text()) + 1 if tally.exists() else 1
        state = "quarantine" if attempts >= MAX_ATTEMPTS else "open"
        (root / state).mkdir(exist_ok=True)
        try:
            os.rename(claim, root / state / task_id)  # one sweeper, so no other sweep moves it
        except FileNotFoundError:
            continue                                  # the holder completed first: nothing to reclaim
        tally.parent.mkdir(exist_ok=True)
        tally.write_text(str(attempts))
        (root / ".claims" / task_id).unlink(missing_ok=True)   # release, or it is unclaimable
        reclaimed.append((task_id, agent, attempts, state))
    return reclaimed
```

The order matters. The move comes first, so a holder that has just finished loses nothing. The token goes last, when the task is back in its place. And run only one sweeper, because the code counts on it.

<details>
<summary>Show the script's output: a task that every holder dies on</summary>

```text
quarantine:
  t=    0  agent-c  claims task-9, then dies
  t= 1200  sweeper  reclaims task-9 from agent-c: attempt 1, to open/
  t= 1210  agent-d  claims task-9, then dies
  t= 2410  sweeper  reclaims task-9 from agent-d: attempt 2, to open/
  t= 2420  agent-e  claims task-9, then dies
  t= 3620  sweeper  reclaims task-9 from agent-e: attempt 3, to quarantine/
  t= 3630  agent-f  claim returns None: nothing left to take
  quarantine/: ['task-9']
```

</details>

> **Watch out.** An agent can also die *between* two steps. If it has created the token and not yet moved the file, the task lies in `open/` and nobody can take it. This sweeper never notices, because it looks only into `claimed/`. `complete()` has such a gap too: between its last two lines, the task is in no folder, and its text is lost. So write the result first and delete the claim afterwards. A real sweeper also looks for old tokens without a claim or a finished task.

How long should a lease be? Longer than honest work needs between two renewals, and short enough that a dead agent's task does not lie around all afternoon. As an illustration, take fifteen minutes for a small branch, and an hour if a full build is part of it.

> **Tip.** Renew after progress, such as a finished tool call. If a timer in the harness renews by itself, a hung model call keeps its task for ever. The timer proves that the process is alive, and not that anybody is cooking.

---

## 5. Git worktrees for edit isolation

Now everybody has a different dish. Put all eight cooks into one kitchen, and they still get in each other's way. Two agents in one folder overwrite each other's files, and one agent's rollback wipes out the other's work ([post 08](hrn-008)).

A **git worktree** is a second working folder for the same repository, with a branch of its own:

```bash
git worktree add ../wt-ada    -b agent/ada
git worktree add ../wt-linus  -b agent/linus
git worktree add ../wt-grace  -b agent/grace
```

Each agent edits in its own folder. When its work has been checked ([post 11](hrn-011)), the branch goes back to the main line through a gate, which we build in Section 7.

![One repository with one object database and one history above three worktrees, each on its own branch: wt-ada, wt-linus, wt-grace. Every branch returns to main through one merge gate that lands it only if the candidate merge builds and passes its tests. A note says what the worktrees still share: stash, branches, settings, hooks, processes, network and credentials.](diagrams/02-worktree-isolation.svg)

*Three kitchens and one larder. What stands at the lower left is still shared.*

A worktree is cheap, because all of them use one store of commits. The tenth agent costs you another set of files and not another copy of ten years of history. It also means that they share more than you might think.

> **Predict first.** `ada` is half-way through an edit and puts it aside with `git stash`. In another worktree, `linus` types `git stash pop`. What happens?
>
> - **A.** Nothing, because `linus` has stashed nothing.
> - **B.** Git refuses, because the stash belongs to another branch.
> - **C.** `ada`'s half-finished edit appears in `linus`'s files, and `ada`'s stash is empty.

<details>
<summary>Check your prediction</summary>

**C.** We tried it. The stash is stored once for the repository, under `refs/stash`, and `pop` takes whatever lies on top. Branches are shared as well, and so are the repository's settings and its hooks. An agent in its own worktree can still move another agent's branch, or `main`.

</details>

So a worktree keeps apart the files and the current branch, and it is no wall. The stash, all branches, the settings and the hooks belong to everybody. Three habits belong to it:

- **Never answer a refusal with `--force`.** Git does not check out one branch in two worktrees, and `--force` "overrides these safeguards" ([manual](https://git-scm.com/docs/git-worktree)). We forced it. The next commit from the second folder silently took back what the first agent had just committed. The likely culprit is not a person but a harness that retries with `--force`. Let it pick a new branch name instead.
- **Set up each worktree.** It contains the files that git tracks and nothing else: no installed packages, no `.env`. This, and not disk space, is what the tenth agent costs.
- **Clear up, with care.** `git worktree remove` refuses if there are uncommitted changes or new files. Ignored files, such as `.env` or a local database, it deletes without a word, so copy them out first. Old branches are swept by nobody. Delete them with `git branch -d` and not with `-D`, which also throws away work that was never merged.

<details>
<summary>How Claude Code handles this (checked on 24 December 2026)</summary>

- **Setup.** "A worktree is a fresh checkout, so initialize your development environment there." A file `.worktreeinclude` lists ignored files, such as `.env`, that Claude Code copies into each worktree that it creates with git. Remember that each copy is one more place where a secret lies.
- **Fences.** In an isolated session, it blocks its editing tools from the main checkout, and it blocks git commands that visibly point there. A script, `cp` or a shell redirect can still get there.
- **Locks.** It locks a worktree while its agent runs. If the process is killed, a later periodic sweep releases that lock. Until then, `git worktree unlock` does it. Locks that you set yourself stay.
- **Large files.** If Git Large File Storage (LFS) was set up with `git lfs install --local`, the new worktree holds small pointer files until you run `git lfs pull` in it.

Source: ["Run parallel sessions with worktrees"](https://code.claude.com/docs/en/worktrees).

</details>

The project does not call git. Its `worktree_for()` makes one plain folder for each agent, which keeps the tests simple.

---

## 6. Choosing the isolation boundary

Where do the agents run, and how far do you trust what they execute? These two questions choose the isolation, and the claim comes with it.

| Where the agents run | Isolation | How they claim | What it costs |
|---|---|---|---|
| One computer, tasks that you trust | A worktree for each agent | Exclusive create in one board folder, outside the worktrees | Setting up and clearing away worktrees |
| Many computers, or separate containers | A clone for each agent, from one central repository | A lock file, pushed | A pull and a push in every cycle, and a slightly old picture of the board |
| One computer, tasks that could do damage | A container for each task, with a clone inside | Either | Images to maintain, and time to start |

The compiler run is the second row. The third row is the one that is easily skipped. In a worktree, each agent still shares the computer's processes, network, environment variables and credentials with all the others. If the tasks run code that the agents have written, you need the walls of [post 14](hrn-014).

> **Good to know.** Stripe gives each of its coding agents a cloud computer of its own, ready within ten seconds, and says that git worktrees "wouldn't scale at Stripe" ([Alistair Gray](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents), 9 February 2026). Its code runs to hundreds of millions of lines.

---

## 7. Merge and conflict handling

Separate kitchens put the problem off until everything stands on one table. Carlini reports that "Merge conflicts are frequent, but Claude is smart enough to figure that out". How many you get depends on how the work was divided, and less on how big the pieces are.

Those are the conflicts that git sees. Here is the other kind.

> **Find the mistake.** `ada` renames the function `parse_expr` to `parse_expression` and changes all seven places that call it. Meanwhile, `linus` adds an eighth call to `parse_expr`. "Both branches pass all tests," says `linus`, "and git merges them without a conflict. We can push." What is wrong?

<details>
<summary>Show the mistake</summary>

**Nobody has tested the combination.** In the merged code, the eighth call asks for a function that no longer exists. The two edits are in different lines, so git has nothing to complain about. Each branch is fine, and the fault exists only in the two together. This is called a **semantic conflict**.

</details>

So test the **candidate merge**, the main line as it would look afterwards, and let it land only if the tests pass. This is a **merge gate**:

```bash
set -e                                         # in a fresh clone; stop at the first failure
git fetch origin main agent/ada
git switch --detach origin/main
git merge --no-ff origin/agent/ada || { git merge --abort; exit 1; }   # git sees a conflict
./run_tests                                    # the tests see the other kind
git push origin HEAD:main                      # refused if main has moved: start again
```

The `--abort` is easy to forget. In our first version it was missing. After one real conflict, the gate's folder was stuck in the middle of a merge, and it rejected the next branch too, which was perfectly good. The compiler's author built such a gate as well, when new work kept breaking old work: a pipeline with stricter rules, so that "new commits can't break existing code".

> **Watch out.** A gate knows only what its tests check. A branch can also change the tests, and "all green" is easy to reach by deleting a red one. So have a person look at every branch that changes or deletes a test. And it runs code that agents wrote, so keep the right to push away from the step that runs the tests ([post 14](hrn-014)).

You need not build this yourself. Graydon Hoare wrote the merge robot bors for the Rust project to "automatically maintain a repository of code that always passes all the tests" ([2014](https://graydon2.dreamwidth.org/1597.html)). GitHub's [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) follows the same rule.

A gate holds only if nobody can walk round it. Protect `main` on the server, so that the agents cannot push to it. And count a task as done when its branch has *landed*. If the gate refuses it, the task goes back to `open/`, the way the sweeper does it and not with a second `add`, which would delete a live token. The agents work side by side, and their results come through the door one at a time.

---

## 8. Throughput against coordination cost

One at a time: that is where the bill arrives. Suppose that a task takes an agent 30 minutes, and the gate needs 8 minutes for each branch. Four agents then produce 8 branches an hour.

> **Predict first.** You go from 4 agents to 16. How many more branches land in an hour?
>
> - **A.** None.
> - **B.** About 8 more, because the gate slows things down.
> - **C.** 24 more, four times as many in all.

<details>
<summary>Check your prediction</summary>

**A.** The gate can handle $60 / 8 = 7.5$ branches an hour. Four agents already produce 8, a little more than that. The other twelve produce a queue.

</details>

The general rule: $N$ agents need $T$ minutes for a branch, and the gate needs $G$. Then $\min(N/T,\ 1/G)$ branches land per minute. The gate is full at $N^* = T/G$ agents, here $30/8 = 3.75$. [`gate_ceiling.py`](codebox) prints the table for these invented numbers:

| Agents | Branches produced per hour | The gate can take | Landed per hour | Gain over the row above |
|---|---|---|---|---|
| 1 | 2.0 | 7.5 | 2.0 | +2.0 |
| 2 | 4.0 | 7.5 | 4.0 | +2.0 |
| 3 | 6.0 | 7.5 | 6.0 | +2.0 |
| 4 | 8.0 | 7.5 | **7.5** | +1.5 |
| 8 | 16.0 | 7.5 | 7.5 | 0 |
| 16 | 32.0 | 7.5 | 7.5 | 0 |

The waiting branches also grow old, and old branches conflict more. What helps is a faster gate. At 4 minutes, 15 branches an hour can land, and 7.5 agents are useful. A merge queue can also test several candidates at once, each together with those ahead of it.

> **Tip.** Measure $G$ before you choose $N$. It is one run of your tests, and it is cheaper than twelve agents in a queue.

How fast must a real gate be? At Stripe, over 1,300 merged pull requests a week are written entirely by agents and reviewed by people ([Alistair Gray](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents-part-2), 19 February 2026, *reported*). If they all went through a single gate, spread evenly over the 168 hours of a week, that would be $1{,}300 / 168 = 7.74$ an hour, or 7.75 minutes for each, day and night. The division is ours. Stripe does not say that it has a single gate.

### Sixteen agents and one bug

The gate is not the only limit. The compiler's many small tests were ideal for a swarm, because each agent took a different one. Then came the Linux kernel, "one giant task": "Every agent would hit the same bug, fix that bug, and then overwrite each other's changes." And so "Having 16 agents running didn't help because each was stuck solving the same task" (Carlini, 2026).

The repair was a different way of cutting the work, and not more agents. GCC compiled most of the kernel, and the new compiler only a random selection of files. Now each agent met a different bug.

So watch *what* your branches conflict with. Conflicts with the main line are the ordinary price of parallel work. If branches conflict with *each other*, and more so with every agent you add, the work is divided badly, and no merge gate will repair that.

---

## 9. At-least-once execution, not exactly-once

In the third year the fever passes. At seven your cousin stands at the door with two loaves, beside the friend who ran out at half past six and bought some. Nobody broke a rule. The line had expired, and somebody else took it.

An exclusive claim promises that no two agents hold a task *at the same time*. It does not promise that the work is done only once. [`leases.py`](codebox) plays this through:

![A timeline in simulated seconds, 0 to 1,800, in three lanes. Agent A claims task-7 at 0, renews at 300 and goes quiet. The sweeper finds the lease live at 900 and expired at 1,200, and reopens the task. Agent B claims it at 1,210, writes settings.toml and completes at 1,500. Agent A wakes at 1,800, finds the file unchanged, and its completion is refused.](diagrams/03-at-least-once.svg)

*Every step follows the rules, and the task still runs twice.*

<details>
<summary>Show the script's output</summary>

```text
at-least-once:
  t=    0  agent-a  claims task-7; lease to t=900
  t=  300  agent-a  renews, then goes quiet; lease to t=1200
  t=  900  sweeper  lease still live, nothing to do
  t= 1200  sweeper  lease expired: task-7 back to open/ (attempt 1)
  t= 1210  agent-b  claims task-7
  t= 1500  agent-b  does the work: settings.toml written
  t= 1500  agent-b  completes: task-7 in done/
  t= 1800  agent-a  wakes, does the work: settings.toml unchanged
  t= 1800  agent-a  completion refused: 'agent-a' has not claimed 'task-7'
  board: {'open': 0, 'claimed': 0, 'done': 1}; settings.toml: 'retries = 3\n'
```

</details>

From outside, a dead agent and a slow one look the same. Both are silent. A shorter lease disturbs more agents that are alive, and a longer one leaves more dead tasks lying. No length is right for both. So we accept **at-least-once execution**: every task may run more than once, and we make sure that the second time does no harm. Two loaves are fine. Two wedding cakes are a conversation.

There are three ways, and they add up:

- **Make the work idempotent,** which means that doing it twice leaves the same result as doing it once. "Make sure that `settings.toml` says three retries" is idempotent. "Add a line to `settings.toml`" is not. Often it is only a matter of how you phrase the task.
- **Let the gate throw duplicates away.** If two branches made exactly the same change, the second merge changes nothing. Agents rarely write the same text twice, though. In our test, two different wordings in one place became a conflict, and in two different files *both* landed.
- **Check the owner when the task is completed.** That is this function, to read and not to copy:

```python
    def complete(self, task_id: str, agent: str, result: str = "") -> None:
        """Mark a claimed task done. Only the agent that claimed it may complete it."""
        _check_name(task_id)
        _check_name(agent)
        claim = self.root / "claimed" / f"{task_id}.{agent}"
        if not claim.exists():
            raise ValueError(f"{agent!r} has not claimed {task_id!r}")
        claim.unlink()
        (self.root / "done" / task_id).write_text(result, encoding="utf-8")
```

> **Find the mistake.** "`complete()` refuses an agent that has lost its claim," says a colleague. "So late work can never reach `main`." What did they miss?

<details>
<summary>Show the mistake</summary>

**The refusal protects the board and not the code.** When `complete()` says no, the late agent has long finished its branch, and may have sent it to the gate. The check itself has two holes as well. It never looks at the lease, so a late agent is accepted until the sweeper has come by. And if two sessions use the name `ada`, the function cannot tell the old one from the new. In our test it accepted the old one's work.

</details>

### Let the gate count

Martin Kleppmann described this for locks in general: "You cannot fix this problem by inserting a check on the lock expiry just before writing back to storage" ([8 February 2016](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)). A process can be paused exactly between the check and the write. So the *receiver* has to check.

The tool for this is the **fencing token**, "a number that increases (e.g. incremented by the lock service) every time a client acquires the lock". The receiver turns away writes "on which the token has gone backwards". (It is a number, and not the token file of Section 2.)

Here the receiver is the merge gate, and the sweeper already counts the attempts. Let the harness write that number on the branch, and give the gate two rules:

- **Refuse a task that has landed.** A lease can expire while its branch is in the gate. Then the first attempt lands, and this rule turns the second away. Put the task's name into the merge commit, so that `main` itself is the record.
- **Refuse an old number.** Compare it with the board's current count, and not only with the numbers that the gate has seen, because the late branch may arrive first. This rule decides for the agent that holds the task *now*. It matters most where one attempt writes several times.

Now the work may happen twice, and it lands once. You pay for the loser's tokens. This holds for what goes through the gate, one branch at a time. An email that the task has sent, or an order that it has placed, went out twice.

---

## 10. Failure isolation across the swarm

A swarm has one real advantage. There is no lead whose crash stops everybody. If one agent dies, its task returns to the board, and the rest go on. The shared parts can still fail for all: the repository, the gate and the sweeper.

And agents will die. Suppose that each fails at a task with a probability of 5%, independently of the others. In a round with 16 tasks, the chance of at least one failure is $1 - 0.95^{16} = 56.0\%$ (invented rate, computed in [`gate_ceiling.py`](codebox)). So the sweeper is no emergency exit. It is in use on an ordinary Tuesday.

If the cause is shared, such as a rate limit or a broken test environment, many fail together. Then the attempt counter sends healthy tasks into quarantine. Look at *how many* arrive there at once before you read them one by one.

> **Tip.** Put the agent, the task and the attempt number on every line of the trace ([post 21](hrn-021)). Without them, sixteen stories are mixed into one that nobody can read. For the tasks in quarantine, name a person who looks at them ([post 15](hrn-015)).

---

## 11. Make it run

The scripts in the [code panel](codebox) need only Python. Start with [`claim_race.py`](codebox): eight threads and 400 tasks, eight times over. Look for the row of zeros, and then for how unevenly the threads shared the work.

<details>
<summary>Show the script's output</summary>

```text
8 trials, 400 tasks, 8 threads released by a barrier
double claims per trial: [0, 0, 0, 0, 0, 0, 0, 0]
claims per trial:        [400]
board after each trial:  [(('open', 0), ('claimed', 400), ('done', 0))]
every claim file names the agent that was told it won: True
```

A last line, which changes from run to run, shows how many tasks each agent got in the first trial. [`rename_race.py`](codebox) takes about a minute, and its counts belong to the computer that it runs on. The project's own demo lets three agents take turns on seven tasks and ends with `board: {'open': 0, 'claimed': 0, 'done': 7}`.

</details>

## Case file: two oak boards for signpost 118

The association below is invented, and so are its numbers. The rules come from this post.

You look after the paths of a large hiking association. Three thousand signposts need new texts: destinations, distances, walking times. Twelve agents write them on one computer. Each has a worktree, a file for every signpost, and a board as in this post, with leases of 30 minutes. As the last step of its task, an agent emails the finished text to a workshop, which carves it into oak.

An agent needs 24 minutes for a signpost. The gate needs 6, because it redraws the whole map for every branch. On Monday evening you see a long queue.

> **Case question 1.** At this rate, 3,000 texts take 300 hours at the gate. What do you change?
>
> - **A.** Let the gate check five texts in one go, with one map.
> - **B.** Start another twelve agents.
> - **C.** Switch the gate off for texts that merge without a conflict.

<details>
<summary>Check your answer</summary>

**A.** The gate lands 10 texts an hour, and four agents would be enough to keep it busy. Twelve produce 30 an hour. If five go through in the same 6 minutes, the gate can take 50, and the agents set the pace: 100 hours. When a group fails, check its five one by one. B makes the queue longer. C removes the only place where the texts meet.

</details>

On Tuesday a walker calls. One text says "Eagle Hut 6.2 km". The next one, a kilometre further on, says "Eagle Hut 2.1 km". The path to the hut has been moved. One agent put the new distance on the first signpost, while another wrote the second from the old map. Both branches passed.

> **Case question 2.** Which check would have caught this?
>
> - **A.** Running each branch's own check a second time before it lands.
> - **B.** A stricter setting for git, so that it reports more conflicts.
> - **C.** A check on the merged texts that compares neighbouring signposts on a path.

<details>
<summary>Check your answer</summary>

**C.** Each text is plausible alone, and the contradiction exists only between the two. The gate did test the merged result, and it had no rule about neighbours, so it saw nothing. The two texts are in different files, so git has nothing to report at any setting.

</details>

On Thursday the workshop delivers two oak boards for signpost 118. One says 4.5 km, the other 4.6. The log shows that agent 7 fell silent for 40 minutes, agent 2 took the task over, and then agent 7 woke up and finished as well. `complete()` refused agent 7, as it should.

> **Case question 3.** What prevents the next pair of boards?
>
> - **A.** Leases of two hours instead of 30 minutes.
> - **B.** Orders go out only after a text has landed, from one place, once for each signpost number.
> - **C.** A line in the prompt: "Order only if you still hold the task."

<details>
<summary>Check your answer</summary>

**B.** Both agents ordered before anybody checked anything, and an order cannot be made idempotent by its sender alone. After landing, there is one text for each signpost, and the number tells you, and the workshop, whether it has been ordered. A only makes the accident rarer, and leaves dead tasks lying for two hours. With C, the agent can lose the task between its check and its email.

</details>

<details>
<summary>Close the case</summary>

You stop the orders on Thursday and compare the workshop's list with the board. Two more signposts have been ordered twice, and for one of them the second board is not yet carved. From Friday on, the gate also compares neighbours, and refuses a second text for the same signpost. A small script orders what has landed, and the workshop turns away a number that it has already had.

Somebody walks to signpost 118 with a measuring wheel. It is 4.5 km. The other board now hangs in the association's kitchen, above the list for the summer party.

</details>

## Common pitfalls

A last look at the traps, each of which you have now met:

1. Taking a rename, or a look before or after it, for a claim, and testing it with one thread.
2. Claims without a time limit, or a claim that carries the old time of its task.
3. Taking a worktree for a wall, or answering git's refusal with `--force`.
4. Landing a branch because it was green alone, or because git saw no conflict.
5. Adding agents behind a gate that is already full.
6. Believing that a refused `complete()` keeps late work out.

---

## Further reading

- Nicholas Carlini, ["Building a C compiler with a team of parallel Claudes"](https://www.anthropic.com/engineering/building-c-compiler) (Anthropic, 5 February 2026): the swarm of Section 1, with its cost, its limits, and much good advice on tests.
- IEEE and The Open Group, [`open()`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html) and [`rename()`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/rename.html) (POSIX, 2024 edition): what each of them promises.
- D. J. Bernstein, [maildir](https://cr.yp.to/proto/maildir.html) (c. 1995): many writers, one folder and no locks.
- Cary G. Gray and David R. Cheriton, ["Leases: An Efficient Fault-Tolerant Mechanism for Distributed File Cache Consistency"](https://doi.org/10.1145/74850.74870) (December 1989): where leases come from.
- Martin Kleppmann, ["How to do distributed locking"](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) (8 February 2016): why the receiver has to check.
- Git, [`git-worktree`](https://git-scm.com/docs/git-worktree), and Anthropic, ["Run parallel sessions with worktrees"](https://code.claude.com/docs/en/worktrees): what is shared, and how a product deals with it.
- Graydon Hoare, ["technicalities: 'not rocket science' (the story of monotone and bors)"](https://graydon2.dreamwidth.org/1597.html) (2014): a main line that always passes its tests.
- Alistair Gray, "Minions: Stripe's one-shot, end-to-end coding agents", [part 1](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents) and [part 2](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents-part-2) (February 2026): many agents, each with a computer of its own.
- Justin Young, ["Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (Anthropic, 26 November 2025): many sessions one after the other, which is the subject of [post 18](hrn-018).
- ai-boost, [awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) (GitHub, 2026): a reading list that includes tools for agents in parallel worktrees.
- [Isolate strategies](ctx-013) in *Context Engineering*: what it costs in tokens to spread work over several agents.

---

## What to read next

- **[Post 18 - Long-horizon and multi-context execution: Ralph loops and context bridging](hrn-018):** for work that is too long for one context, and not only too much for one agent.
- **[Post 23 - The economics of a harness and Harness-as-a-Service](hrn-023):** what each agent costs, and the swarm run as a service.
