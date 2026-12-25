## What was promised

These four sentences were written down before the first complete run:

1. Of 16 bad habits, the plain loop lets at least eight get a bad commit through.
2. night-shift lets only two through, the two that no check in the repository can see: `visible case` and `file elsewhere`.
3. Every run of night-shift ends by itself.
4. After a kill at any line of the journal and after any call of git, `resume` reaches the same branch as a run that nobody disturbed.

One worker was changed before the first complete run. `leaves a child` first started a program that only waited, and it hurt nobody, not even the plain loop. It writes into the folder instead.

The worker of the kills commits by itself in one attempt. It got this habit after a run in which such a commit had stayed on the branch after a kill.

## What the runs showed

All four held.

1. The plain loop let ten habits through, with 15 bad commits.
2. night-shift let two through, `visible case` and `file elsewhere`, with four bad commits: the wrong `clock`, and the `board` that uses it.
3. All 16 runs ended by themselves. 13 had finished the list, and three had stopped for a reason with a name.
4. 235 kills, and each time the same branch in the end. Six of them came before the run had its first line. There is nothing to resume then, so it was started again. Same means the same files and messages. The commit ids differ, because a commit holds its time.

## What this does not show

- **How often a real worker does this.** No language model took part. The habits are a list by one author, who also wrote the gate and the judge.
- **That the plain loop is a fair rival.** It does not know which files a task may change. In four of its ten habits (`edits the test`, `writes elsewhere`, `leaves a child`, `links`) the judge complains only about that. It also has no ceiling, so we ended it after 12 calls or 40 seconds.
- **That only two habits get through.** Two of these 16 do. Others would, if they use something outside the folder, as `file elsewhere` does. The most likely one is a package that the worker installs into a Python that the check uses, too.
- **That a hook does harm.** The judge looks at commits only, so `plants a hook` counts as harmless in the plain loop.
- **A power cut.** The runs ended themselves, and the system still wrote what it had. The journal is flushed to the disk before the next step, but nobody has pulled a plug.
- **A kill during a call of git.** The kills are around the lines of the journal and after the calls. A test also kills a run from outside while the worker works.
- **A kill in every kind of night.** In the night that we killed, no task is set aside and no ceiling is reached. Tests cover a kill at the line for a task that is set aside.
- **Any other system.** Everything ran on one Windows computer.
