"""The night itself: one task after another, one attempt after another, and the gate that every attempt has to pass.

The worker is never asked whether it is done. An attempt ends in one of three ways: it is committed, it is refused with a
sentence that says why, or the run stops for a reason that has a name.
"""

from __future__ import annotations

import contextlib
import json
import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import proc
from .journal import Attempt, Journal, Story, story
from .place import LINK, SUBMODULE, GitError, Place, PlaceError
from .tasks import Plan, Task, allows

NOTE = "Edit files in the folder where you were started. Do not commit, switch branches, stash or change git's settings."
BY_CHECKS = ("check", "old", "left")  # refusals that needed a check to run
FAILURES = 3  # in a row, and a task is set aside; at two tasks one after the other, and the run stops
CEILINGS = ("minutes", "dollars", "cost unknown")


class Stop(Exception):
    def __init__(self, why: str, said: str) -> None:
        super().__init__(said)
        self.why, self.said = why, said


@dataclass(frozen=True)
class Refusal:
    kind: str
    reason: str  # one sentence, and a rule for later attempts
    report: str = ""  # what the program printed


def differences(old: dict[str, str], new: dict[str, str]) -> str:
    return listed([k for k in {**old, **new} if old.get(k) != new.get(k)])


def read_usage(place: Place) -> dict[str, Any] | None:
    """What the worker says it has used. Whatever is not clearly a number of at least 0 counts as not said."""
    try:
        if not place.usage.is_file() or place.usage.stat().st_size > 65536:
            return None
        said = json.loads(place.usage.read_bytes())
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(said, dict):
        return None
    kept = {}
    for key in ("dollars", "input_tokens", "output_tokens"):
        value = said.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value < 1e15 and math.isfinite(value):
            kept[key] = value
    return kept or None


class Shift:
    def __init__(self, plan: Plan, place: Place, journal: Journal, say: Callable[[str], None], hold: int | None = None) -> None:
        self.plan, self.place, self.journal, self.say, self.hold = plan, place, journal, say, hold
        self.until = time.monotonic() + plan.max_minutes * 60
        self.configuration = place.configuration()

    @property
    def story(self) -> Story:
        return story(self.journal.records)

    def run(self) -> str:
        """Work until the list is done or something stops us. Returns the name of the stop, or "" at the end."""
        try:
            for task in self.in_order():
                self.work_on(task)
            now = self.story
            if later := [t.id for t in self.plan.tasks if t.id not in now.passed and t.id not in now.ended]:
                raise Stop(
                    "worker fails", f"These tasks are still open: {', '.join(later)}. `night-shift resume` tries them again."
                )
        except Stop as stop:
            return self.stop(stop.why, stop.said)
        except KeyboardInterrupt:
            return self.stop("interrupted", "Somebody stopped the run.")
        except (GitError, PlaceError, OSError) as error:
            return self.stop("folder trouble", str(error))
        self.journal.write("end")
        return ""

    def in_order(self) -> list[Task]:
        """The order of the list. But what was set aside in an earlier session comes last, with the tasks that need it."""
        late = set(self.story.aside)
        for task in self.plan.tasks:
            if late & set(task.needs):
                late.add(task.id)
        return sorted(self.plan.tasks, key=lambda t: t.id in late)

    def stop(self, why: str, said: str) -> str:
        # A worker that was cut off may have moved the branch, and `resume` would not know who it was.
        now = self.story
        if now.lost:
            said += " The attempt that was running is lost, and `night-shift resume` makes it again."
            with contextlib.suppress(GitError):
                self.place.set_branch(now.good)
        self.journal.write("stop", why=why, said=said)
        self.say(f"Stopped: {why}. {said}")
        return why

    def work_on(self, task: Task) -> None:
        now = self.story
        if task.id in now.passed or task.id in now.ended:
            return
        if missing := [n for n in task.needs if n in now.ended]:
            return self.end_task(task, "skipped", f"it needs {', '.join(missing)}")
        if missing := [n for n in task.needs if n not in now.passed]:
            return self.say(f"{task.id}: waits for {', '.join(missing)}.")
        if task.id not in now.red:
            # Red first: a check that passes before any work says nothing about the work.
            refusal = self.checks(now.good, [task])
            self.journal.write("first", task=task.id, passes=refusal is None)
            if refusal is None:
                return self.say(f"{task.id}: already passes, so there is nothing to do.")
        while True:
            now = self.story
            failing = now.failing
            if sum(a.task == task.id for a in failing) >= FAILURES:
                self.journal.write("aside", task=task.id)
                self.say(f"{task.id}: set aside, because {FAILURES} times in a row {failing[0].reason}.")
                if len(failing) >= 2 * FAILURES:
                    raise Stop("worker fails", f"The worker failed {len(failing)} times in a row, at more than one task.")
                return
            refused = [a for a in now.refused(task.id) if a.kind != "worker"]
            if refused and self.seen_before(refused[-1], refused[:-1]):
                return self.end_task(task, "no progress", "the same change came back")
            if len(refused) >= self.plan.max_attempts:
                return self.end_task(task, "attempts used up", f"{len(refused)} were refused")
            self.ask_the_meters()
            if self.attempt(task):
                return

    def end_task(self, task: Task, why: str, said: str) -> None:
        self.journal.write("end_task", task=task.id, why=why, said=said)
        self.say(f"{task.id}: {why}, because {said}.")

    @staticmethod
    def seen_before(last: Attempt, earlier: list[Attempt]) -> bool:
        """The same files, refused for the same reason. After another mistake, such as a commit of its own, they may

        still be right.
        """
        same = [a for a in earlier if a.tree == last.tree and last.tree and last.kind not in ("limit", "nothing")]
        return any(a.reason == last.reason or a.kind == last.kind in BY_CHECKS for a in same)

    # The meters

    def left(self) -> float:
        return self.until - time.monotonic()

    def ask_the_meters(self) -> None:
        self.minutes()
        now, ceiling = self.story, self.story.ceiling
        if ceiling is None:
            return
        if now.unknown:
            raise Stop("cost unknown", "An attempt did not say what it cost, and unknown is not zero.")
        if now.spent >= ceiling or now.spent + now.dearest > ceiling + 1e-9:
            said = f"{now.spent:.2f} dollars are spent, and the dearest attempt so far cost {now.dearest:.2f}."
            raise Stop("dollars", f"{said} One more like it would cross {ceiling:.2f}.")

    def minutes(self) -> None:
        if self.left() <= 0:
            raise Stop("minutes", f"{self.plan.max_minutes:g} minutes are over.")

    def program(self, argv: tuple[str, ...], limit: float, **more: Any) -> proc.Ended:
        """Run a worker or a check, but not beyond the end of the shift."""
        self.minutes()
        ended = proc.run(argv, seconds=min(limit, self.left()), hold=self.hold, **more)
        if ended.how == "time":
            self.minutes()
        return ended

    # One attempt

    def attempt(self, task: Task) -> bool:
        now = self.story
        number = sum(a.task == task.id for a in now.attempts) + 1
        self.say(f"{task.id}: attempt {number} ...")
        proc_env = proc.environment({"NIGHT_SHIFT_USAGE": str(self.place.usage)})
        self.place.before_a_worker()
        self.journal.write("attempt", task=task.id, number=number)
        limit = min(self.plan.worker_timeout, self.left())
        ended = proc.run(self.plan.worker, self.place.work, proc_env, limit, self.message(task, number, now), self.hold)
        self.journal.write(
            "worker", how=str(ended), seconds=round(ended.seconds, 1), usage=read_usage(self.place), tail=ended.tail
        )
        if ended.how == "time":
            self.minutes()
        tree, refusal = self.judge(task, ended)
        if refusal is None:
            message = f"{task.id}: {task.goal.splitlines()[0]}\n\nPassed: {json.dumps(task.check, ensure_ascii=False)}\n"
            commit = self.place.write_commit(tree, now.good, message)
            # The line comes first. If we are killed between the two, `resume` finds a commit that has passed and a
            # branch that does not have it yet, and moves the branch.
            self.journal.write("accept", task=task.id, tree=tree, parent=now.good, commit=commit)
            self.place.move_branch(commit, now.good)
            self.place.reset(self.place.work, commit)
            self.say(f"{task.id}: passed, commit {commit[:10]}.")
        else:
            self.journal.write("refuse", kind=refusal.kind, reason=refusal.reason, report=refusal.report, tree=tree)
            self.place.put_back(now.good)
            self.say(f"{task.id}: refused, because {refusal.reason}.")
        if self.story.ceiling is not None and self.story.unknown:
            raise Stop("cost unknown", "This attempt did not say what it cost, and unknown is not zero.")
        return refusal is None

    def message(self, task: Task, number: int, now: Story) -> str:
        refused = now.refused(task.id)
        last = f"Refused, because {refused[-1].reason}.\n{refused[-1].report}".strip() if refused else None
        rules = list(dict.fromkeys(f"{a.task}: {a.reason}" for a in now.attempts if a.result == "refused"))
        return json.dumps(
            {
                "goal": task.goal,
                "files": task.files,
                "check": task.check,
                "attempt": number,
                "report": last,
                "rules": rules[-20:],
                "note": NOTE,
            }
        )

    # The gate

    def judge(self, task: Task, ended: proc.Ended) -> tuple[str, Refusal | None]:
        """Returns what the worker has left behind, as a tree, and why it is refused, or None."""
        now = self.story
        self.same_configuration()  # before any other question to git
        try:
            moved = self.place.moved(now.good)
            tree = self.place.snapshot(now.good)
            changes = self.place.changes(now.good, tree)
        except (GitError, OSError) as error:
            return "", Refusal("files", "git could not read what the worker left", str(error))
        if not ended.ok:
            # Too long or too loud can lie in the task, so that counts as an attempt. An error of the worker does not.
            return tree, Refusal("limit" if ended.how in ("time", "output") else "worker", f"the worker {ended}", ended.tail)
        if not changes and not moved:
            hidden = [p for p in self.place.ignored() if allows(task.files, p)]
            said = f" that git sees, and it ignores {listed(hidden)}" if hidden else ""
            return tree, Refusal("nothing", f"nothing was changed{said}")
        if outside := [c.path for c in changes if not allows(task.files, c.path)]:
            return tree, Refusal("outside", f"this task may not change {listed(outside)}")
        if odd := [c.path for c in changes if c.mode in (LINK, SUBMODULE)]:
            return tree, Refusal("outside", f"links and repositories are not taken: {listed(odd)}")
        if moved:
            return tree, Refusal("moved", "; ".join(moved))
        for a in now.refused(task.id):
            if a.tree == tree and a.kind in BY_CHECKS:
                return tree, Refusal(a.kind, f"this is the change of attempt {a.number} again: {a.reason}", a.report)
        old = [t for name in now.passed for t in self.plan.tasks if t.id == name]
        refusal = self.checks(tree, [task, *old])
        self.same_configuration()  # the checks have run the worker's code
        if refusal is None and (moved := self.place.moved(now.good)):
            refusal = Refusal("moved", "while the checks ran, " + "; ".join(moved))
        return tree, refusal

    def checks(self, tree: str, tasks: list[Task]) -> Refusal | None:
        """Run the check of the first task, then those of the others, each on a clean checkout of the tree."""
        env = proc.without_secrets(self.plan.allow_env)
        for position, task in enumerate(tasks):
            try:
                self.place.reset_check(tree)
            except GitError as error:
                return Refusal("files", "git could not check out what the worker left", str(error))
            ended = self.program(task.check, self.plan.check_timeout, folder=self.place.check, env=env)
            touched = self.place.touched(tree)  # this also puts the folder back, so that nobody is blamed for what a check did
            whose = "its check" if position == 0 else f"the check of the finished task {task.id}"
            if not ended.ok:
                return Refusal("old" if position else "check", f"{whose} {ended}", ended.tail)
            if touched:
                return Refusal("left", f"{whose} changed files of the repository: {listed(touched)}")
        return None

    def same_configuration(self) -> None:
        """If git's settings changed, a person has to look. It may have been the worker, or you in another window, and

        we neither trust the new settings nor overwrite them.
        """
        new = self.place.configuration()
        if new != self.configuration:
            said = f"Settings, hooks or ignore rules of git are not as they were: {differences(self.configuration, new)}."
            raise Stop("repository changed", said)


def listed(paths: list[str]) -> str:
    return ", ".join(paths[:5]) + (f" and {len(paths) - 5} more" if len(paths) > 5 else "")
