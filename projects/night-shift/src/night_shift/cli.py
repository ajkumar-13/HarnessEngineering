"""The command line: start a run, go on with it, and read in the morning what has happened."""

from __future__ import annotations

import argparse
import io
import math
import signal
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from . import __version__, proc
from .journal import FORMAT, Journal, JournalError, Lock, Story, read, story
from .place import GitError, Place, PlaceError, Repo, wipe
from .shift import CEILINGS, Shift, differences
from .tasks import EXAMPLE, NAME, ListError, Plan, allows, load, parse

LIST = "night-shift.toml"


class Refused(Exception):
    """A command that cannot do its work now. The message says what to do instead."""


def plain(text: object) -> str:
    """Text for a terminal and a report. A worker's output could hold control characters that move the cursor."""
    return "".join(c if c.isprintable() or c == "\n" else f"<{ord(c):x}>" for c in str(text))


def say(text: str) -> None:
    print(plain(text), flush=True)


class Desk:
    """Where the runs of the repository are."""

    def __init__(self) -> None:
        self.repo = Repo(Path.cwd())
        self.home = self.repo.common / "night-shift"
        self.damaged: list[str] = []

    def file(self, name: str) -> Path:
        return self.home / name / "journal.jsonl"

    def base(self, name: str) -> Path:
        return self.repo.top.parent / f"{self.repo.top.name}-night-shift-{name}"

    def runs(self) -> list[tuple[str, Story]]:
        """Every run whose first line was written, oldest first. A damaged journal is named, and does not stop the others."""
        found = []
        for file in self.home.glob("*/journal.jsonl"):
            try:
                if records := read(file)[0]:
                    now = story(records)
                    parse(now.start["list"], Path(now.start["list_file"]).parent)
                    found.append((file.parent.name, now))
            except (JournalError, ListError) as error:
                self.damaged.append(file.parent.name)
                print(plain(f"The journal {file} is damaged, and that run is left alone. {error}"), file=sys.stderr)
        return sorted(found, key=lambda x: (x[1].start["at"], x[0]))

    def pick(self, name: str | None) -> tuple[str, Story]:
        runs = self.runs()
        if name is None and runs:
            return next((r for r in runs if not r[1].over), runs[-1])
        for run in runs:
            if run[0] == name:
                return run
        if name in self.damaged:
            raise Refused(
                f"So night-shift cannot tell how {name!r} stands. Its branch is night-shift/{name}. If you do not need the "
                f"rest, delete {self.base(name)} and {self.home / name} by hand, and then call `git worktree prune`."
            )
        raise Refused(f"There is no run {name!r} in the repository." if name else "There is no run in the repository yet.")

    def place(self, now: Story, plan: Plan) -> Place:
        return Place(self.repo, Path(now.start["base"]), self.home / now.start["name"], now.start["branch"], plan.keep)


def can_start(plan: Plan, repo: Repo, commit: str, path: Path) -> None:
    """Mistakes that only this computer and its repository can show."""
    here = path.resolve().parent.as_posix()
    for whose, argv in [("The worker", plan.worker), *((f"The check of task {t.id!r}", t.check) for t in plan.tasks)]:
        if gone := [word for word in argv if word.startswith(here + "/") and not Path(word).exists()]:
            raise ListError(f"{whose} names {gone[0]!r}, and there is no such file.")
    if proc.find(plan.worker[0], repo.top) is None:
        raise ListError(f"The worker {plan.worker[0]!r} was not found. Give the full path, or put it on the PATH.")
    for task in plan.tasks:
        if "/" not in task.check[0] and "\\" not in task.check[0] and proc.find(task.check[0], repo.top) is None:
            raise ListError(f"The check of task {task.id!r} starts {task.check[0]!r}, which was not found on the PATH.")
    for folder in plan.keep:
        if repo.tracked(commit, folder):
            raise ListError(
                f"keep names {folder!r}, but the repository has files in it. Only folders without tracked files can stay."
            )


def init(path: Path) -> int:
    try:
        with path.open("x", encoding="utf-8", newline="\n") as file:
            file.write(EXAMPLE)
    except FileExistsError:
        raise Refused(f"{path} exists already, and was not changed.") from None
    say(f"Wrote {path}. Put in your worker and your tasks, then try `night-shift check`.")
    return 0


def check(path: Path) -> int:
    """Every check once, on the current commit, in a folder that is deleted afterwards."""
    _, plan = load(path)
    desk = Desk()
    commit = desk.repo.head()
    can_start(plan, desk.repo, commit, path)
    trouble = 0
    with Lock(desk.home) as lock:
        place = Place(desk.repo, desk.base("only_checks"), desk.home, None, plan.keep)  # with _, no run can have this name
        if place.foreign():
            raise Refused(f"`check` needs the folder {place.base} for itself, and there is something else in it.")
        try:
            place.prepare(commit)
            for task in plan.tasks:
                for file in {name for word in task.check for name in (word, word.replace(".", "/") + ".py")}:
                    if allows(task.files, file) and desk.repo.tracked(commit, file):
                        say(f"{task.id}: the worker may change {file}, which its own check names")
                place.reset_check(commit)
                ended = proc.run(
                    task.check, place.check, proc.without_secrets(plan.allow_env), plan.check_timeout, hold=lock.fd
                )
                touched = place.touched(commit)
                if ended.how != "exit" or touched:
                    trouble += 1
                    said = f"changes files of the repository: {', '.join(touched[:5])}" if touched else str(ended)
                    say(f"{task.id}: TROUBLE, the check {said}")
                elif ended.ok:
                    trouble += 1
                    say(f"{task.id}: PASSES ALREADY, so a run would not work on it")
                else:
                    last = ended.tail.splitlines()[-1:] or ["it printed nothing"]
                    say(f"{task.id}: fails, as it should before the work ({last[0]})")
        finally:
            place.close()
    say(
        f"The list is fine: {len(plan.tasks)} task{'s' * (len(plan.tasks) > 1)}."
        if not trouble
        else f"{trouble} of {len(plan.tasks)} checks need a look."
    )
    return 1 if trouble else 0


def run(path: Path, name: str | None) -> int:
    text, plan = load(path)
    desk = Desk()
    commit = desk.repo.head()
    can_start(plan, desk.repo, commit, path)
    with Lock(desk.home) as lock:
        for other, now in desk.runs():
            if not now.over:
                raise Refused(
                    f"The run {other!r} is not finished. Go on with `night-shift resume`, or end it with "
                    f"`night-shift close {other} --give-up`."
                )
        name = free_name(desk, name)
        if desk.repo.uncommitted():
            say("Your folder has changes that are not committed. They are not part of this run and stay as they are.")
        journal = Journal(desk.file(name))
        where = {"branch": f"night-shift/{name}", "base": str(desk.base(name)), "commit": commit}
        what = {"list": text, "list_file": str(path.resolve()), "max_dollars": plan.max_dollars}
        journal.write("start", format=FORMAT, version=__version__, name=name, **where, **what)
        place = desk.place(story(journal.records), plan)
        try:
            place.prepare(commit)
        except (GitError, PlaceError, OSError) as error:
            place.close()
            place.drop_branch(commit)  # it is ours, because the name was free
            journal.close()
            wipe(desk.home / name)
            raise Refused(f"The run could not start. {error}") from None
        say(f"Run {name!r} on the new branch night-shift/{name}, in {place.base}")
        return work(plan, place, journal, lock)


def free_name(desk: Desk, name: str | None) -> str:
    def taken(n: str) -> bool:
        try:
            started = desk.file(n).exists() and read(desk.file(n))[0]
        except JournalError:
            started = True
        return bool(started or desk.base(n).exists() or desk.repo.commit(f"refs/heads/night-shift/{n}"))

    if name is not None:
        if not NAME.fullmatch(name):
            raise Refused("A name has 1 to 40 small letters, digits and hyphens.")
        if taken(name):
            raise Refused(f"There is already a run, a branch or a folder for {name!r}. Choose another name.")
        return name
    today = date.today().isoformat()
    return next(n for i in range(1, 1000) if not taken(n := today if i == 1 else f"{today}-{i}"))


def resume(max_dollars: float | None, unknown_cost: float | None, settings_ok: bool) -> int:
    desk = Desk()
    with Lock(desk.home) as lock:
        name, now = desk.pick(None)
        if now.over:
            raise Refused(f"The run {name!r} is finished. `night-shift run` starts a new one.")
        plan = parse(now.start["list"], Path(now.start["list_file"]).parent)
        place = desk.place(now, plan)
        changed = differences(now.configuration, place.configuration()) if now.configuration else ""
        if changed and not settings_ok:
            raise Refused(
                f"git's settings, hooks or ignore rules are not as they were when the run last looked: {changed}. "
                "If you know the change, add --settings-ok."
            )
        ceiling = now.ceiling if max_dollars is None else max_dollars
        if ceiling is not None and now.unknown and unknown_cost is None:
            raise Refused(
                f"{len(now.unknown)} attempt(s) did not say what they cost, and the ceiling is {ceiling:.2f} dollars. "
                "Look it up, and add --unknown-cost DOLLARS for all of them together."
            )
        journal = Journal(desk.file(name))
        if journal.cut_line:
            say("The last line of the journal was cut off in the middle. It is dropped.")
        repair(desk, place, now, journal)
        # What a worker has left in the folders since the last line, nobody has judged. So they are made again.
        place.renew(now.good)
        if plan.keep:
            say(f"The folders for the checks are new, so {', '.join(plan.keep)} begins empty.")
        journal.write("resume", max_dollars=ceiling)
        if unknown_cost is not None and now.unknown:
            journal.write("cost", dollars=unknown_cost)
        try:
            if Path(now.start["list_file"]).read_text(encoding="utf-8-sig") != now.start["list"]:
                say("The list was edited after the start. This run goes on with the list it started with.")
        except (OSError, UnicodeDecodeError):
            say("The list is gone or cannot be read. This run goes on with the list it started with.")
        say(f"Going on with run {name!r}. {count(now, plan)}.")
        return work(plan, place, journal, lock)


def repair(desk: Desk, place: Place, now: Story, journal: Journal) -> None:
    """The journal and the branch have to tell the same story. There is one gap that a kill can leave between them."""
    ref = f"refs/heads/{now.start['branch']}"
    branch = desk.repo.commit(ref)
    after = [r["what"] for r in journal.records][::-1]
    between = "accept" in after and not {"attempt", "first", "end_task"} & set(after[: after.index("accept")])
    if branch == now.good:
        if between and not now.stop:
            say("The last session ended just after a commit. The branch has it, so nothing is missing.")
    elif between and branch == now.parent and desk.repo.commit(now.good) is not None:
        say(
            "The last session ended between the journal and the branch. "
            "That change had passed every check, so the branch gets it now."
        )
        place.move_branch(now.good, now.parent)
    elif branch is None and not now.attempts:
        say("The last session ended before the branch was made.")
    else:
        way = "".join(f"`git branch -m {b} {b.replace('/', '-')}` and then " for b in place.in_the_way())
        raise Refused(
            f"The journal says that {now.start['branch']} is at {now.good}, but it is at {branch or 'no commit at all'}. "
            f"Nothing was changed. If the journal is right, put the branch back with {way}`git update-ref {ref} {now.good}`. "
            "If the branch is right, `night-shift close --give-up` ends this run, and a new one can start from your commit."
        )


def work(plan: Plan, place: Place, journal: Journal, lock: Lock) -> int:
    shift = Shift(plan, place, journal, say, lock.fd)
    journal.write("ready", configuration=shift.configuration)
    why = shift.run()
    now = shift.story
    journal.close()
    say(f"{count(now, plan)}. `night-shift report` tells the rest.")
    if why:
        return 3 if why in CEILINGS else 1
    return 0 if len(now.made) == len(plan.tasks) else 1


def close(name: str | None, give_up: bool) -> int:
    desk = Desk()
    with Lock(desk.home):
        name, now = desk.pick(name)
        if not now.over and not give_up:
            raise Refused(f"The run {name!r} is not finished. Add --give-up if you do not want to go on with it.")
        desk.place(now, parse(now.start["list"], Path(now.start["list_file"]).parent)).close()
        if not now.over:
            journal = Journal(desk.file(name))
            journal.write("end", why="given up")
            journal.close()
    say(f"The folders of run {name!r} are deleted. The branch {now.start['branch']} and the journal stay.")
    say(promise(desk, now))
    return 0


def count(now: Story, plan: Plan) -> str:
    more = f", already passing: {len(now.already)}" if now.already else ""
    return f"Passed: {len(now.made)} of {len(plan.tasks)}{more}"


def promise(desk: Desk, now: Story) -> str:
    """What can be said about the branch as it is, and not as we have left it."""
    at = desk.repo.commit(f"refs/heads/{now.start['branch']}")
    if at == now.good == now.start["commit"]:
        return "There is no commit from this run."
    if at == now.good:
        return "Every commit of this run passed its own check and the checks of all finished tasks before it."
    return (
        f"Careful: the branch is at {at[:10] if at else 'no commit'}, and the last commit that passed is {now.good[:10]}. "
        "night-shift has not checked what else is on the branch."
    )


def state_of(now: Story, task: str) -> str:
    if task in now.already:
        return "already passes"
    return "passed" if task in now.passed else now.ended.get(task, "worker fails" if task in now.aside else "open")


def stop_of(now: Story) -> str:
    return "at the end of the list" if now.over and not now.stop else now.stop or "still running, or killed"


def status(name: str | None) -> int:
    name, now = Desk().pick(name)
    say(f"Run {name!r} on {now.start['branch']}, last good commit {now.good[:10]}")
    for task in parse(now.start["list"], Path(now.start["list_file"]).parent).tasks:
        say(f"  {task.id:<24} {state_of(now, task.id):<18} {sum(a.task == task.id for a in now.attempts)} attempts")
    say(f"  {'finished' if now.over else 'not finished'}: {stop_of(now)}")
    return 0


def report(name: str | None, out: Path | None) -> int:
    desk = Desk()
    name, now = desk.pick(name)
    text = plain(markdown(name, now, promise(desk, now)))
    if out is None:
        if isinstance(sys.stdout, io.TextIOWrapper):
            sys.stdout.reconfigure(encoding="utf-8")  # so that `report > file` holds the same text as --out
        print(text, end="")
    else:
        out.write_text(text, encoding="utf-8", newline="\n")
    return 0


def markdown(name: str, now: Story, promise: str) -> str:
    plan = parse(now.start["list"], Path(now.start["list_file"]).parent)
    said = now.named_costs or any(a.dollars is not None for a in now.attempts)
    money = f"{now.spent:.2f} dollars, as the worker{' and you' * bool(now.named_costs)} said" if said else "not said"
    lines = [
        f"# Run {name}",
        "",
        f"- Branch: `{now.start['branch']}`, from `{now.start['commit'][:10]}` to `{now.good[:10]}`",
        f"- {count(now, plan)}",
        f"- Ended: {stop_of(now)}",
        f"- Time: {now.seconds / 60:.1f} minutes. Cost: {money}"
        + (f", and {len(now.unknown)} attempts did not say" if now.unknown and now.spent else ""),
        "",
        promise,
        "",
        "Whether a check asks the right question is for you to see.",
        "",
        "| task | state | attempts | commit |",
        "|---|---|---:|---|",
    ]
    for task in plan.tasks:
        mine = [a for a in now.attempts if a.task == task.id]
        commit = next((f"`{a.commit[:10]}`" for a in mine if a.commit), "")
        lines.append(f"| {task.id} | {state_of(now, task.id)} | {len(mine)} | {commit} |")
    for task in plan.tasks:
        mine = [a for a in now.attempts if a.task == task.id]
        if mine:
            lines += ["", f"## {task.id}", "", "> " + task.goal.replace("\n", "\n> "), ""]
        for a in mine:
            cost = "" if a.dollars is None else f", {a.dollars:.2f} dollars"
            end = f"{a.result}, because {a.reason}" if a.reason else a.result
            lines.append(f"- Attempt {a.number} ({a.seconds:.0f} s{cost}): {end}")
    return "\n".join(lines) + "\n"


def dollars(text: str) -> float:
    value = float(text)
    if not math.isfinite(value) or value < 0:
        raise ValueError
    return value


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="night-shift", description="Lets a worker try a list of tasks, and commits only what passes its checks."
    )
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name, what in (
        ("init", f"write an example {LIST}"),
        ("check", "read the list and run every check once on the current commit"),
        ("run", "start a run"),
    ):
        p = sub.add_parser(name, help=what)
        p.add_argument("--list", type=Path, default=Path(LIST), help=f"the list (default: {LIST} in this folder)")
        if name == "run":
            p.add_argument("--name", help="name of the run and its branch (default: today's date)")
    p = sub.add_parser("resume", help="go on with the unfinished run")
    p.add_argument("--max-dollars", type=dollars, help="a new ceiling for the whole run")
    p.add_argument("--unknown-cost", type=dollars, help="what the attempts without a bill have cost together")
    p.add_argument("--settings-ok", action="store_true", help="go on although git's settings or hooks have changed")
    for name, what in (("status", "say in a few lines how a run stands"), ("report", "write the report of a run, as Markdown")):
        p = sub.add_parser(name, help=what)
        p.add_argument("name", nargs="?", help="the run (default: the unfinished or the newest one)")
        if name == "report":
            p.add_argument("--out", type=Path, help="write into this file")
    p = sub.add_parser("close", help="delete the two folders of a run; its branch and journal stay")
    p.add_argument("name", nargs="?")
    p.add_argument("--give-up", action="store_true", help="also if the run is not finished")
    return ap


def interrupt(*_: object) -> None:
    raise KeyboardInterrupt


def main(argv: Sequence[str] | None = None) -> int:
    a = parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # Windows writes an old character set into a file or a pipe
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")
    for name in ("SIGTERM", "SIGBREAK", "SIGHUP"):  # a polite end is an interruption, like Ctrl+C
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), interrupt)
    try:
        match a.command:
            case "init":
                return init(a.list)
            case "check":
                return check(a.list)
            case "run":
                return run(a.list, a.name)
            case "resume":
                return resume(a.max_dollars, a.unknown_cost, a.settings_ok)
            case "status":
                return status(a.name)
            case "report":
                return report(a.name, a.out)
            case _:
                return close(a.name, a.give_up)
    except (ListError, Refused, JournalError, GitError, PlaceError, OSError) as error:
        print(plain(error), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Stopped.", file=sys.stderr)
        return 1
