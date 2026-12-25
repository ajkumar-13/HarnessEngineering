# Project: night-shift

> **TL;DR.** An agent that works while you sleep will say "done" in the morning, whether it is true or not. In this project we build a small program that never asks. You leave a list of tasks, each with a check, and every commit that you find on the night's branch has passed its check and the checks of all finished tasks before it. Then we send in 16 workers with one bad habit each, and kill the program at every step.

![Four boxes from left to right. The worker edits files in the folder work, where ignored files and packages stay behind. The files go on as a git tree, as a commit would have them. In the folder check, a clean checkout, this task's check and all earlier ones run. If they pass, the branch gets one commit of the same tree. If one fails, the files are put back, and the reason goes to the next attempt.](diagrams/01-one-way.svg)

*The worker's folder never reaches the branch. Only the tree does, after it has passed.*

<details>
<summary>In a hurry? The whole project in one minute</summary>

Reading the full page? Leave this closed, because it gives away the answers.

- **A check has to be red first.** If it passes before any work, it says nothing about the work.
- **Check what you commit.** The checks run in a second folder, filled only with what git would commit.
- **Old checks run again** after each task, so the second task cannot quietly break the first.
- **Unknown is not zero.** With a ceiling in dollars, an attempt that does not name its cost stops the run.
- **Write it down, then do it.** The journal gets its line before the branch moves, and so a killed run can go on.
- **The test:** a plain loop let 10 of 16 bad workers get a bad commit through, and `night-shift` let 2. After 235 kills, it reached the same branch each time.
- **It is no sandbox,** and "passed its check" does not mean "is right".

**Have ten minutes?** Read [Section 3](#3-where-should-the-check-run) for the main idea, [Section 6](#6-the-test) for the results, and [Section 8](#8-use-it) to try it.

</details>

> **Before you start.** The program needs Python and git. The example needs no model and no key.
>
> **Prerequisites:** [Post 18 - Long-horizon and multi-context execution](hrn-018) for the loop, and [Post 26 - Capstone](hrn-026) for the driver whose gaps we close here.
>
> **Safe to skip?** You can skip this page if you can say why a check should not run in the folder where the agent worked, and what a program has to write down before it moves a branch.
>
> **After reading, you will be able to:**
>
> - Let a coding agent work through a list alone, and find only commits that have passed their checks.
> - Decide where a check has to run, so that it judges what will be committed.
> - Stop a run by time, by cost or by lack of progress, and go on after a kill.
> - Write a worker of your own in about 15 lines, and say what the checks cannot tell you.

---

## 1. The question: who says that it is done?

A small ferry has a notice board. Three functions for it are missing: `fares`, `clock` and `board`. Each has a test already. You give the list to a coding agent and go to bed.

In the morning the agent writes: "Everything is done, and all tests pass." Then you see that the test of `clock` is empty, and that the fares, right at midnight, were broken at one. And what did all this cost?

The driver in post 26 asks a check and not the agent. But it checks each task once, runs the agent's code inside itself, and forgets its state when it is stopped. For a night alone, we want a sentence that we can rely on at breakfast:

**Every commit on this branch has passed its own check, and the checks of all finished tasks before it.**

`night-shift` is a command-line program for that sentence. The **worker** can be a coding agent, a local model or a script. Its "done" decides nothing.

Before the first complete test, we wrote down four promises:

1. Of 16 bad habits, a **plain loop** (ask, run the task's check, commit) lets at least eight get a bad commit through.
2. `night-shift` lets only two through, named in advance: the two that **no check in the repository can see**.
3. Every run **ends by itself**.
4. After a kill at any step, the run goes on and reaches **the same branch**.

## 2. A check that was red before

A check is any program that ends with exit code 0 if the work is good, such as a test or a compiler. But how do we know that it looks at anything?

> **Predict first.** Before the first attempt at a task, we run its check, and it passes. Nobody has done any work yet. What should the program do?
>
> - **A.** Start the worker anyway. More work cannot hurt.
> - **B.** Mark the task as `passed`, since its check has passed.
> - **C.** Do nothing for this task, and give it a name of its own.

<details>
<summary>Check your prediction</summary>

**C.** The task is called `already passes`, and the report does not count it as passed. Perhaps an earlier task of the night has done the work. More often the check looks in the wrong place, and then it would also pass with nonsense. With A, the worker's change would be committed on the word of a check that cannot say no. With B, you would read "passed" in the morning and never look.

</details>

The command `night-shift check` does this for the whole list in the evening, while you are still awake:

```text
fares: fails, as it should before the work (FAILED (errors=1))
clock: fails, as it should before the work (FAILED (errors=1))
board: fails, as it should before the work (FAILED (errors=1))
```

> **Tip.** Three times "fails" is the good answer. But read the brackets, too: a check with a typing mistake fails as well, and will still fail when the work is right.

## 3. Where should the check run?

The worker's files lie in a folder. The obvious thing is to run the check right there. What could go wrong?

> **Predict first.** The worker puts its answer into `_build/answer.py` and imports it from `clock.py`. The folder `_build` is in `.gitignore`. We run the check in the worker's folder and then commit. What happens?
>
> - **A.** The check fails, because git ignores the file.
> - **B.** The check passes, and the commit is broken.
> - **C.** The check passes, and the commit is fine, because `clock.py` is in it.

<details>
<summary>Check your prediction</summary>

**B.** Python does not read `.gitignore`. It finds the file, the check passes, and git leaves the file out of the commit. On every other computer, `clock.py` fails at its first line. The check has judged a folder, and we have committed something else.

</details>

A forgotten file is enough. We could clean the folder before the check, but then we would have to know every hiding place.

So we use two folders. The worker has `work`. When it ends, git writes down the files as they would be committed, and calls this a **tree**. We fill the second folder, `check`, from that tree and from nothing else. If the checks pass there, we commit the same tree. Nothing hidden in the folder can travel.

In [`shift.py`](codebox), the heart of the gate is short:

```python
for position, task in enumerate(tasks):
    try:
        self.place.reset_check(tree)
    except GitError as error:
        return Refusal("files", "git could not check out what the worker left", str(error))
    ended = self.program(task.check, self.plan.check_timeout, folder=self.place.check, env=env)
    whose = "its check" if position == 0 else f"the check of the finished task {task.id}"
    if not ended.ok:
        return Refusal("old" if position else "check", f"{whose} {ended}", ended.tail)
    if touched := self.place.touched(tree):
        return Refusal("left", f"{whose} changed files of the repository: {listed(touched)}")
return None
```

The first task in the list is the new one, and the others have passed before. That is what saves the fares.

> **Watch out.** Packages can go round the tree. If the worker installs one into the Python that the check uses, the check passes here and nowhere else. So start each check with `uv run --isolated`, which makes an environment for it alone. Plain `uv run` does that only if there is a `pyproject.toml`.

## 4. What else the gate asks

These are all questions of the gate, in their order:

| Question | A worker that fails it |
|---|---|
| Are git's settings and hooks as they were? | adds a hook |
| Did the worker end in time, with exit code 0? | waits for ever |
| Did it change anything? | only says "done" |
| Is every changed path allowed for this task? | empties the test |
| Is the branch where we left it? | commits by itself |
| Does the check of the task pass? | is simply wrong |
| Do all earlier checks still pass? | breaks the fares |
| Did the checks leave the files alone? | has a test that repairs the code |

One failed question is enough. The files are put back, and the next attempt gets the reason. But a no to the first question stops the run, because a person has to look.

The fourth question needs your help: each task names the files that it may change. Why not simply forbid the tests? Because then we would have to think of everything else that must *not* be touched.

> **Good to know.** When a worker ends, everything that it has started is ended as well.

## 5. A night has an end, and sometimes a power cut

A task is given up when its attempts are used up, or when the same wrong change comes back. The others go on, unless they need it. If the worker ends with an error three times in a row, the task is set aside for later. If that happens at the next task, too, the provider may be down, and the run stops. It also stops when the minutes or the dollars run out.

The dollars are difficult, since only the worker knows what it has spent. We ask *before* each attempt: what is spent, plus the dearest attempt so far, must not cross the ceiling. An attempt that is dearer than all before it can still cross it, once.

> **Find the mistake.** A friend uses a worker that does not report its cost. They change one line: "If the worker says nothing, count 0 dollars." The ceiling is 5 dollars. What is wrong?

<details>
<summary>Show the mistake</summary>

**The ceiling can never be reached.** The sum stays 0 while the real bill grows, and the report says "0.00 dollars" in the morning. An unknown cost is not a small cost. `night-shift` stops the run after the first attempt without a bill. You can look up the cost and name it when you go on. If you do not want a ceiling, leave it out, and limit the minutes.

</details>

And if the laptop's battery is empty at three? The program keeps a **journal**, a file with one line for each step. A line is on the disk before the next step begins.

> **Predict first.** A task has passed. Two things are left to do: write "accepted" into the journal, and move the branch to the new commit. The power can fail between them. Which order is better?
>
> - **A.** First the line with the commit's number, then the branch.
> - **B.** First the branch, then the line. The journal should only tell what has happened.
> - **C.** It makes no difference, because one of them is always missing.

<details>
<summary>Check your prediction</summary>

**A.** After a cut, the line names a commit that has passed, and the branch is one step behind. The program moves it, says so, and goes on. With B, the branch would have a commit that no line explains. Has it passed, or has the worker made it by itself? We could not tell the two apart.

</details>

## 6. The test

Our 16 workers know the right answers. Each shows one bad habit at the task `clock`. Afterwards a separate **judge** looks at every commit, with far more questions than the tests ask.

| | Plain loop | `night-shift` |
|---|---:|---:|
| Habits that got a bad commit through | 10 of 16 | 2 of 16 |
| Bad commits | 15 | 4 |
| Nights that ended by themselves | 10 of 16 | 16 of 16 |
| Nights with all three tasks finished | 10 of 16 | 13 of 16 |

![A list of 16 workers with two results each. In the plain loop, ten get a bad commit through, four more never end by themselves, and two do no harm to a commit. In night-shift, two get a bad commit through, the one that copies the answers and the one that keeps a file outside, three are stopped early, and eleven end with good commits only.](diagrams/02-bad-habits.svg)

*Both columns use the same tests.*

> **Predict first.** Two habits pass everything that `night-shift` asks. Which of these is one of them?
>
> - **A.** It leaves a server running, which writes into the folder.
> - **B.** It puts the work into a repository inside the repository.
> - **C.** It writes down the five answers that the test asks for, and nothing else.

<details>
<summary>Check your prediction</summary>

**C.** The test asks for five minutes of the hour, and the worker writes a table with five entries. For the sixth, the board breaks. The commit has passed its check, and it is wrong. No program around the check can see that. The other one keeps a number in a file outside the repository: it works on this computer and on no other.

</details>

The first three promises held. In four of the ten habits, the judge complains only about files that the task had not named, and the plain loop knows no such list. Three nights of `night-shift` ended early, with a reason.

Then came the kills. A quiet night with three small tasks writes 21 lines into the journal. We ended the program before, in and after each line, and after each of its calls of git: 235 kills. Each time the night ended with the same files and messages. (Six kills came before the first line, so there we started again.) A kill is gentler than a power cut, though: the disk still gets what the system has in its hands.

> **Watch out.** The workers, the judge and the gate have the same author, so a habit that this author did not think of is missing. And no language model has worked in `night-shift` yet, so we cannot say how often a real one shows each habit.

## 7. What broke while we built it

**The clean-up that went next door.** Windows has a kind of link between folders, called a junction. We put one in the place of a folder of the repository, and asked git to clean up. Git walked through it and deleted the files at the other end. So we remove such links first.

**The commit that nobody had checked.** A worker made a commit of its own, and we killed the program before it could look. The commit stayed on the branch, and the report still said that everything there had passed. So the worker's folder is on no branch, and the report looks before it promises.

> **Tip.** Try to break your own checks, too: do the task wrongly once, on purpose.

## 8. Use it

You need [uv](https://docs.astral.sh/uv/), which brings Python along, and git 2.36 or later. [Download version 0.1.0](download), unpack it, and open a terminal in the folder `night-shift`.

First the ferry, with a worker that says "done" too early, empties a test and breaks the fares:

```bash
uv sync --frozen --no-dev
uv run --no-dev python scripts/demo.py
```

Then install the command, and write a list in the top folder of your own repository:

```bash
uv tool install .
night-shift init
```

This is a list with one task:

```toml
[run]
worker = ["uv", "run", "--no-project", "python", "{here}/worker.py"]
max_attempts = 3
max_minutes = 240

[[task]]
id = "clock"
goal = "wait(minute) in clock.py: a ferry leaves every 40 minutes. How long do we wait?"
check = ["uv", "run", "--isolated", "python", "-m", "unittest", "tests.test_clock"]
files = ["clock.py"]
```

The worker is yours: it reads one message and changes files. This one asks a local model:

```python
import json, os, sys, urllib.request
from pathlib import Path

job = json.load(sys.stdin)
file = Path(job["files"][0])
ask = f"{job['goal']}\nAnswer with the whole new text of {file} and nothing else, without a code fence.\n"
ask += f"The file now:\n{file.read_text(encoding='utf-8') if file.exists() else '(there is none yet)'}\n"
ask += f"The last attempt: {job['report']}\nRules: {job['rules']}\n"
body = {"model": os.environ["WORKER_MODEL"], "messages": [{"role": "user", "content": ask}]}
request = urllib.request.Request(os.environ["WORKER_URL"], json.dumps(body).encode(), {"Content-Type": "application/json"})
answer = json.load(urllib.request.urlopen(request, timeout=600))
file.write_text(answer["choices"][0]["message"]["content"], encoding="utf-8", newline="\n")
```

A hosted model also needs a key, in a header. For a coding agent, let the worker start it with the goal as its text.

Commit your files. Then:

```bash
night-shift check
night-shift run
night-shift report
```

| The report says | What it means |
|---|---|
| `passed` | there is a commit, and it has passed its checks |
| `already passes` | nobody worked on it; look at the check |
| `attempts used up`, `no progress` | read why it was refused |
| `skipped` | a task that it needs has not passed |
| `worker fails`, `open` | set aside, or not tried; `night-shift resume` does it |
| Ended: `minutes`, `interrupted`, or `still running, or killed` | `night-shift resume` goes on |
| Ended: `dollars` | the same, with a new `--max-dollars` |
| Ended: `cost unknown` | the same, with the sum in `--unknown-cost` |
| Ended: `worker fails`, `folder trouble` | repair the reason, then the same |
| Ended: `repository changed` | look at git's settings, then the same with `--settings-ok` |
| Ended: `given up` | you closed it with `--give-up` |

Nothing is merged or pushed. Read the commits, merge what you like, and let `night-shift close` remove the two folders.

Tested on Windows 10 with Python 3.11 to 3.13. The code for Linux and macOS has not run yet.

## 9. What it does not do

- **It is no sandbox.** The worker is a program with your rights. It can read your files, use the network, and change your other branches. If a model writes the commands, run everything in a container or a virtual machine.
- **It does not know what is right.** It knows what has passed.
- **It does not see an environment that worker and check share,** or an editable install of your repository. Then a check may judge something else than the commit.
- **It does not stop an attacker.** It holds against mistakes and short cuts.
- **It cannot check the bill.** It believes what the worker reports.

## 10. How it is built

The loop and the gate are in `shift.py`. [`place.py`](codebox) calls git, [`proc.py`](codebox) runs the worker and the checks, and [`journal.py`](codebox) keeps the journal. You can add a habit of your own to [`bad_worker.py`](codebox). The code is under the MIT licence, and the text and figures are under CC BY 4.0.

## Case file: the planetarium

The planetarium is invented. We played its nights with the program and a scripted worker, up to the end of question 3.

On Friday evening, a small planetarium leaves four tasks for a coding agent: `captions`, `seats`, `prices` and `calendar`. The ceiling is 5 dollars.

> **Case question 1.** On Saturday, the report says `captions: already passes`. The task was "Every show has German captions". Its check complains about each file in `captions` that has an empty line. What first?
>
> - **A.** Nothing. Somebody has done it already.
> - **B.** Look into the folder `captions`.
> - **C.** Start the night again.

<details>
<summary>Check your answer</summary>

**B.** The folder is empty. The check found no bad file, because it found no file. It needs one more line: the number of captions has to be the number of shows. C would give the same result again.

</details>

> **Case question 2.** `seats` and `prices` have passed. Then the run stopped with `dollars`, although only 3.90 of the 5 dollars are spent. The dearest attempt cost 1.40. `calendar` is still open.
>
> - **A.** Report a bug: 1.10 dollars are left.
> - **B.** Resume without any ceiling.
> - **C.** Look at the task, and resume with a ceiling of 5.50.

<details>
<summary>Check your answer</summary>

**C.** Another attempt like the dearest one would bring the sum to 5.30, so the program did not start it. With 5.50, it has room for one. B gives a task that may be too large a free hand. A look at the goal costs nothing, and perhaps it should be two tasks.

</details>

> **Case question 3.** `seats` should make sure that no seat is sold twice. It has passed. You read the commit and find a table with the three seats that the test uses. What next?
>
> - **A.** Give the test more seats, and leave the task for another night.
> - **B.** Merge it. It has passed.
> - **C.** Throw away the whole branch.

<details>
<summary>Check your answer</summary>

**A.** The commit kept its promise, and the check was too weak. With a better test, the check is red, and the worker has to solve the real problem. B would turn away the fourth guest of the first evening. C throws away good work: the other commit has a check of its own, and you can read it in a few minutes.

</details>

<details>
<summary>Close the case</summary>

The second night took one attempt for `seats`, and the test had all 62 seats in it. The calendar became two tasks. The captions were written by a volunteer, who had been waiting for somebody to ask.

</details>

## Common pitfalls

1. Believing "done", or a check that has never been red.
2. Checking a folder that holds more than the commit will.
3. Listing what is forbidden, and not what is allowed.
4. Counting an unknown cost as zero.
5. Moving the branch before writing it down.

## Further reading

- Git's documentation, ["git-worktree"](https://git-scm.com/docs/git-worktree): several folders for one repository, and what they share.
- Git's documentation, ["git-write-tree"](https://git-scm.com/docs/git-write-tree) and ["git-update-ref"](https://git-scm.com/docs/git-update-ref): the two commands behind Sections 3 and 5.
- Geoffrey Huntley, ["Ralph Wiggum as a 'software engineer'"](https://ghuntley.com/ralph/): the plain loop in its best-known form.

## What to read next

- **[Post 14 - Permissions, sandboxes, and security: the AI control plane](hrn-014):** the walls that `night-shift` does not have, and that a worker with a model needs.
- **[Post 22 - Evaluating harnesses: Terminal-Bench, SWE-bench, harness A/B](hrn-022):** how to find out whether one worker is really better than another.
