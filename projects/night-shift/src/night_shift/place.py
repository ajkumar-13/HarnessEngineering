"""The two folders of a run, and everything that night-shift asks git to do.

The worker gets the folder `work`. When it has ended, git writes down what lies there as one tree. The checks run in the
folder `check`, which is filled from that tree and from nothing else. So whatever the worker has prepared in `work`
and git does not see (an ignored file, an installed package, an empty folder) cannot help a check to pass, and what is
committed is exactly what was checked.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .proc import environment

AUTHOR = {"GIT_AUTHOR_NAME": "night-shift", "GIT_AUTHOR_EMAIL": "night-shift@localhost"}
COMMITTER = {k.replace("AUTHOR", "COMMITTER"): v for k, v in AUTHOR.items()}
# Hooks of the repository are for people, and could change what was checked. What we write should survive a power cut.
SETTINGS = {
    "core.hooksPath": "/dev/null",
    "core.fsync": "committed,reference",
    "core.fsmonitor": "false",
    "core.safecrlf": "false",
    "i18n.commitEncoding": "utf-8",
    "worktree.useRelativePaths": "false",
    "core.sparseCheckout": "false",  # the user may want a part of the files, but a check needs all of them
    "gc.auto": "0",
}
LINK, SUBMODULE = "120000", "160000"
# What git needs in its own folder for a worktree. All else there is left from somebody: a lock, a merge, a note.
NEEDED = ("HEAD", "commondir", "config.worktree", "gitdir", "index", "info")


class GitError(Exception):
    """git refused. The message is git's own."""


class PlaceError(Exception):
    """A folder of the run cannot be brought into a known state."""


@dataclass(frozen=True)
class Change:
    path: str
    mode: str  # the new one; "000000" if the path was deleted


def git(*args: str, cwd: Path, env: dict[str, str] | None = None, stdin: str = "", plain: bool = False) -> str:
    settings = [] if plain else [word for k, v in SETTINGS.items() for word in ("-c", f"{k}={v}")]
    try:
        r = subprocess.run(
            ["git", *settings, *args],
            cwd=cwd,
            env=environment({"GIT_TERMINAL_PROMPT": "0", **(env or {})}),
            input=stdin.encode("utf-8", "surrogateescape"),
            capture_output=True,
            timeout=600,
            check=False,
        )
    except FileNotFoundError:
        raise GitError("night-shift needs the program git, and did not find it (or the folder where it should run).") from None
    except subprocess.TimeoutExpired:
        raise GitError(f"git {args[0]} did not end within ten minutes.") from None
    if r.returncode != 0:
        raise GitError(f"git {args[0]}: {r.stderr.decode('utf-8', 'replace').strip() or f'exit code {r.returncode}'}")
    return r.stdout.decode("utf-8", "surrogateescape")


def names(output: str) -> list[str]:
    return [part for part in output.split("\0") if part]


def is_link(path: Path) -> bool:
    """A symbolic link, or a junction, which is Windows' other kind of link to a folder."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)


def wipe(path: Path) -> None:
    """Delete a file or folder. Links are removed and never followed."""

    def again(function, name, _error) -> None:  # Windows does not delete a file that is marked read-only, as git's are
        os.chmod(name, stat.S_IWRITE)
        function(name)

    def open_up(folder: str) -> None:  # elsewhere, a folder without rights hides what is in it
        os.chmod(folder, 0o700)
        for entry in os.scandir(folder):
            if entry.is_dir(follow_symlinks=False):
                open_up(entry.path)

    if is_link(path):
        # Windows has links to folders and links to files, and the target may be gone, so the link itself is asked.
        folder = getattr(os.lstat(path), "st_file_attributes", 0) & 0x10
        os.rmdir(path) if folder else os.unlink(path)
    elif path.is_dir():
        if sys.platform != "win32":
            open_up(str(path))
        full = "\\\\?\\" + os.path.abspath(path) if sys.platform == "win32" else str(path)  # allows long paths
        shutil.rmtree(full, **{"onexc" if sys.version_info >= (3, 12) else "onerror": again})  # type: ignore[arg-type]
    elif path.exists():
        os.chmod(path, stat.S_IWRITE)
        path.unlink()


class Repo:
    """The user's repository. Nothing here writes to its files, its index or its branches."""

    def __init__(self, start: Path) -> None:
        try:
            top, common = git(
                "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-common-dir", cwd=start
            ).splitlines()
        except (GitError, ValueError) as error:
            raise GitError(f"{start} is not inside the working tree of a git repository ({error}).") from None
        self.top, self.common = Path(top), Path(common)

    def commit(self, name: str) -> str | None:
        try:
            return git("rev-parse", "--verify", "--quiet", name + "^{commit}", cwd=self.common).strip()
        except GitError:
            return None

    def head(self) -> str:
        try:
            return git("rev-parse", "--verify", "--quiet", "HEAD^{commit}", cwd=self.top).strip()
        except GitError:
            raise GitError("The repository has no commit yet. night-shift starts from a commit, so make one first.") from None

    def uncommitted(self) -> bool:
        return bool(git("--no-optional-locks", "status", "--porcelain", cwd=self.top).strip())

    def tracked(self, commit: str, path: str) -> bool:
        return bool(git("ls-tree", "-r", "--name-only", commit, "--", path, cwd=self.common))


class Place:
    def __init__(self, repo: Repo, base: Path, scratch: Path, branch: str | None, keep: Sequence[str] = ()) -> None:
        self.repo, self.base, self.scratch, self.keep = repo, base, scratch, tuple(keep)
        self.work, self.check, self.usage = base / "work", base / "check", base / "usage.json"
        self.ref = f"refs/heads/{branch}" if branch else None  # without a branch there is only the folder for checks
        self.known: dict[str, tuple[list[str], set[str]]] = {}
        self.good = ""  # the last good commit, which HEAD of both folders names
        self.holds = ""  # what `check` is known to hold at the moment, exactly
        self.private: dict[Path, bytes] = {}

    def foreign(self) -> bool:
        """Is there something in the folder that we have not made? What a killed `check` has left is ours: git knows it."""
        if self.base.exists() and not self.base.is_dir():
            return True
        names = {p.name for p in self.base.iterdir()} if self.base.exists() else set()
        return bool(names - {self.check.name}) or bool(names and self.admin(self.check) is None)

    # Making the folders, and mending them

    def prepare(self, good: str) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        self.good = good
        if self.ref and self.repo.commit(self.ref) is None:
            git("update-ref", "--no-deref", self.ref, good, "", cwd=self.repo.common)
        self.reset(self.check, good)
        if self.ref:
            self.reset_work(good)
        self.holds = good
        self.private = self.private_settings()

    def private_settings(self) -> dict[Path, bytes]:
        """git can have settings for one worktree alone. They could make a checkout differ from what is committed."""
        files = {p: admin / "config.worktree" for p in (self.work, self.check) if (admin := self.admin(p))}
        return {p: f.read_bytes() if f.is_file() else b"" for p, f in files.items()}

    def before_a_worker(self) -> None:
        wipe(self.usage)
        self.holds = ""  # from here on, somebody else can write into both folders

    def admin(self, place: Path) -> Path | None:
        """git's own folder for this worktree, found from git's side, because a worker can edit the .git file on ours."""
        here = os.path.normcase(os.path.realpath(place / ".git"))
        for entry in sorted((self.repo.common / "worktrees").glob("*/gitdir")):
            if os.path.normcase(os.path.realpath(entry.read_text("utf-8").strip())) == here:
                return entry.parent
        return None

    def pointer(self, place: Path) -> bool:
        """Does the .git file in the folder still lead to git's folder for it?"""
        admin, file = self.admin(place), place / ".git"
        try:
            return admin is not None and os.path.samefile(file.read_text("utf-8").strip().removeprefix("gitdir: "), admin)
        except (OSError, ValueError):
            return False

    def make(self, place: Path) -> None:
        wipe(place)
        git("worktree", "add", "-f", "-f", "--no-checkout", "--detach", str(place), self.good, cwd=self.repo.common)

    def reset_check(self, tree: str) -> None:
        """Call this before every check. It does nothing if the check before has just been cleaned up after."""
        if tree != self.holds:
            self.reset(self.check, tree)
        self.holds = ""  # whoever asked will run something there

    def reset_work(self, good: str) -> None:
        """Put `work` back, and look whether that has worked. If not, throw the folder away and make a new one."""
        self.reset(self.work, good)
        try:
            if not self.changes(good, self.snapshot(good)):
                return
        except GitError:
            pass
        self.make(self.work)
        self.reset(self.work, good)
        if odd := self.changes(good, self.snapshot(good)):
            raise PlaceError(
                "git sees changes in a fresh checkout, so an attempt could not be told from them: "
                f"{', '.join(c.path for c in odd[:5])}. Often the cause is line endings: "
                "`git add --renormalize .` and a commit repair that."
            )

    def reset(self, place: Path, tree: str) -> None:
        if not self.pointer(place):
            self.make(place)
        try:
            self.fill(place, tree)
        except (GitError, OSError):  # for example a file that Windows still holds, or a name that git cannot delete
            time.sleep(0.5)
            self.make(place)
            self.fill(place, tree)

    def fill(self, place: Path, tree: str) -> None:
        self.tidy(place)
        self.git(place, "read-tree", tree, fresh=True)
        self.remove_traps(place, tree)
        self.git(place, "update-index", "-q", "--refresh", fails=True)  # so that only files that differ are written
        self.git(place, "checkout-index", "-f", "-a")
        self.clean(place)
        self.give_index(place)

    def tidy(self, place: Path) -> None:
        """git's own folder for the worktree, as it was: its settings, HEAD, and nothing unfinished.

        HEAD names a commit and no branch. So a worker that commits does not move the night's branch, also if we are killed
        before we have noticed.
        """
        admin = self.admin(place)
        if admin is None:
            raise GitError(f"git does not know the folder {place} any more.")
        refs = ("refs", "reftable", "logs") if (admin / "reftable").exists() else ()
        for left in [p for p in admin.iterdir() if p.name not in (*NEEDED, *refs)]:
            wipe(left)
        if place in self.private and self.private_settings()[place] != self.private[place]:
            (admin / "config.worktree").write_bytes(self.private[place])
        if refs:
            self.git(place, "update-ref", "--no-deref", "HEAD", self.good)
        else:
            (admin / "HEAD").write_text(self.good + "\n", encoding="ascii", newline="\n")  # also over one that git cannot read

    def give_index(self, place: Path) -> None:
        """The folder's own index is for the worker and the checks, who may ask git for a diff. We do not rely on it."""
        admin = self.admin(place)
        assert admin is not None
        shutil.copyfile(self.index(place), admin / "index")

    def remove_traps(self, place: Path, tree: str) -> None:
        """Three things that `git clean` leaves alone or falls for, in every folder that belongs to the tree:

        - a link in place of the folder (git would follow a junction, and delete the files at its other end),
        - a repository inside the folder,
        - an untracked .gitignore, which can hide itself and everything beside it.
        """
        if tree not in self.known:
            entries = [e.partition("\t") for e in names(git("ls-tree", "-r", "-t", "-z", tree, cwd=self.repo.common))]
            folders = [path for what, _, path in entries if " tree " in what]
            self.known[tree] = (folders, {path for _, _, path in entries if path.endswith(".gitignore")})
        folders, tracked = self.known[tree]
        for folder in ["", *folders]:  # parents come before their children
            here = place / folder
            if folder and is_link(here):
                wipe(here)
            if folder and os.path.lexists(here / ".git"):
                wipe(here / ".git")
            ignore = f"{folder}/.gitignore".lstrip("/")
            if ignore not in tracked and os.path.lexists(place / ignore):
                wipe(place / ignore)

    def clean(self, place: Path) -> None:
        """In `work`, ignored files may stay: they never reach a check. In `check`, only the folders named in `keep`."""
        more = [] if place == self.work else ["-x", *(word for k in self.keep for word in ("-e", "/" + k))]
        self.git(place, "clean", "-q", "-ffd", *more)

    def close(self) -> None:
        for place in (self.work, self.check):
            admin = self.admin(place)
            wipe(place)
            if admin is not None:
                wipe(admin)
        wipe(self.base)

    def renew(self, good: str) -> None:
        """Both folders and git's side of them, from nothing. Who knows what a worker did in a session that was killed."""
        self.close()
        self.prepare(good)

    def drop_branch(self, commit: str) -> None:
        if self.ref and self.repo.commit(self.ref) == commit:
            git("update-ref", "--no-deref", "-d", self.ref, commit, cwd=self.repo.common)

    # Looking

    def index(self, place: Path) -> Path:
        return self.scratch / f"index-{place.name}"

    def git(self, place: Path, *args: str, fresh: bool = False, fails: bool = False) -> str:
        """git in one of the folders, with an index of our own. The worker can put marks into the folder's index that

        make git overlook a file. `fresh` begins with an empty one, so that every file is read and not only its date.
        """
        index, admin = self.index(place), self.admin(place)
        if admin is None:
            raise GitError(f"git does not know the folder {place} any more.")
        if fresh:
            for old in (index, index.with_name(index.name + ".lock")):
                old.unlink(missing_ok=True)
        try:
            return git(*args, cwd=place, env={"GIT_DIR": str(admin), "GIT_WORK_TREE": str(place), "GIT_INDEX_FILE": str(index)})
        except GitError:
            if fails:
                return ""
            raise

    def snapshot(self, good: str) -> str:
        """What lies in `work`, as a git tree. Ignored files are not in it, just as they would not be in a commit."""
        self.git(self.work, "read-tree", good, fresh=True)
        self.git(self.work, "add", "-A")
        return self.git(self.work, "write-tree").strip()

    def changes(self, old: str, new: str) -> list[Change]:
        """Every path that differs. A renamed file is a deleted and a new one, and so both of its names are seen."""
        parts = names(git("diff-tree", "-r", "-z", "--raw", "--no-renames", old, new, cwd=self.repo.common))
        return [Change(path, line.split()[1]) for line, path in zip(parts[::2], parts[1::2], strict=True)]

    def touched(self, tree: str) -> list[str]:
        """Files of the tree that a check has changed in `check`. Reads the contents, because a date can be set back.

        If there are none, the folder and git's side of it are put back for the next check.
        """
        self.holds = ""
        try:
            self.tidy(self.check)
            self.git(self.check, "read-tree", tree, fresh=True)
        except GitError:  # git's side of the folder is gone
            self.make(self.check)
            return [".git"]
        found = names(self.git(self.check, "ls-files", "-z", "--modified", "--deduplicate"))
        if not found:
            self.remove_traps(self.check, tree)
            self.clean(self.check)
            self.give_index(self.check)
            self.holds = tree
        if not self.pointer(self.check):
            self.make(self.check)
            self.holds = ""
        return found

    def ignored(self) -> list[str]:
        return names(self.git(self.work, "ls-files", "-z", "--others", "--ignored", "--exclude-standard"))

    def moved(self, good: str) -> list[str]:
        """What a worker has done to the branch and the folders, apart from editing files."""
        found = []
        # for-each-ref also names what lies below: night-shift/n/old is another branch, and not ours.
        listed = self.git(self.work, "for-each-ref", "--format=%(refname) %(objectname) %(symref)", self.ref or "")
        ours = [line.split()[1:] for line in listed.splitlines() if line.split()[0] == self.ref]
        at, *more = ours[0] if ours else [""]
        if at != good:
            found.append("the branch was moved")
        if more:
            found.append("the branch was made a second name for another one")  # our next commit would have moved that one
        head, name = self.git(self.work, "rev-parse", "HEAD", "--symbolic-full-name", "HEAD").split()
        if head != good:
            found.append("HEAD was moved, for example by a commit")
        elif name != "HEAD":
            found.append("HEAD was put on a branch")
        if not all(self.pointer(p) for p in (self.work, self.check)):
            found.append("a .git file was changed")
        elif self.private_settings() != self.private:
            found.append("git's settings for one of the folders were changed")
        if more := sorted(p.name for p in self.base.iterdir() if p not in (self.work, self.check, self.usage)):
            found.append(f"something was written beside the folder: {', '.join(more[:5])}")
        return found

    def set_branch(self, good: str) -> None:
        assert self.ref is not None
        git("update-ref", "--no-deref", self.ref, good, cwd=self.repo.common)

    def put_back(self, good: str) -> None:
        """After a refused attempt: the branch, the folder beside, and the files."""
        self.base.mkdir(parents=True, exist_ok=True)
        for extra in [p for p in self.base.iterdir() if p not in (self.work, self.check, self.usage)]:
            wipe(extra)
        self.set_branch(good)
        if not self.pointer(self.check):
            self.make(self.check)
        self.reset_work(good)

    def configuration(self) -> dict[str, str]:
        """git's settings, hooks and private ignore rules, each as a hash. A worker could change what git does or sees."""
        seen: dict[str, str] = {}
        listed = git("config", "--list", "--show-origin", "-z", cwd=self.repo.common, plain=True).split("\0")
        for origin, entry in zip(listed[::2], listed[1::2], strict=False):
            key = entry.partition("\n")[0]
            if not key.startswith("branch."):  # written whenever somebody pushes or makes a branch in the evening
                seen[f"{key} in {origin}"] = seen.get(f"{key} in {origin}", "") + entry
        files = [self.repo.common / "info" / name for name in ("exclude", "attributes", "grafts")]
        for hooks in self.hooks():
            # A hook can start files in folders below. But if git's own folder lies below, all of it would count.
            all_below = not self.repo.common.is_relative_to(hooks)
            files += [p for p in sorted(hooks.rglob("*") if all_below else hooks.glob("*")) if p.suffix != ".sample"]
        hashes = {k: hashlib.sha256(v.encode("utf-8", "surrogateescape")).hexdigest() for k, v in seen.items()}
        for file in files:
            if file.is_file():
                with file.open("rb") as content:
                    hashes[str(file)] = hashlib.file_digest(content, "sha256").hexdigest()
        return hashes

    def hooks(self) -> set[Path]:
        """The usual folder, and the one that core.hooksPath names. An empty name switches hooks off, and git has no path."""
        try:
            used = git("rev-parse", "--path-format=absolute", "--git-path", "hooks", cwd=self.repo.top, plain=True).strip()
        except GitError:
            used = ""
        return {self.repo.common / "hooks", *([Path(used)] if used else [])}

    def in_the_way(self) -> list[str]:
        """Branches below ours, such as night-shift/n/old. git cannot have both."""
        return git("for-each-ref", "--format=%(refname:short)", f"{self.ref}/", cwd=self.repo.common).split()

    # Committing

    def write_commit(self, tree: str, parent: str, message: str) -> str:
        out = git(
            "commit-tree", tree, "-p", parent, "-F", "-", cwd=self.repo.common, env={**AUTHOR, **COMMITTER}, stdin=message
        )
        return out.strip()

    def move_branch(self, commit: str, parent: str) -> None:
        """git moves the branch only if it is still at the parent, so nobody's commit can be lost here."""
        assert self.ref is not None
        try:
            git(
                "update-ref",
                "--no-deref",
                "-m",
                "night-shift: passed its checks",
                self.ref,
                commit,
                parent,
                cwd=self.repo.common,
            )
        except GitError:
            if self.repo.commit(self.ref) != commit:  # a git that outlived a killed night-shift may have been first
                raise
        self.good, self.holds = commit, ""
