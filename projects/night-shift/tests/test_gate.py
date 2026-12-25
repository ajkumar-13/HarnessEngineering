"""What a worker may try, and what the gate says. Each test runs real git and real processes."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import Night
from night_shift import place

RIGHT = "P(task).write_text('right')"


def test_a_good_night_leaves_the_user_alone(night: Night, capsys: pytest.CaptureFixture[str]) -> None:
    (night.repo / "README.md").write_text("work in progress")
    (night.repo / "new.txt").write_text("staged")
    night.git("add", "new.txt")
    night.git("stash", "push", "-q", "-m", "mine", "--", "README.md")
    (night.repo / "fares.py").write_text("changed by me")
    night.tasks(RIGHT, {"a.txt": {"goal": "grüße\nin two lines"}, "b.txt": {"needs": ["a"]}, "fares.py": {}})
    index = (night.repo / ".git" / "index").read_bytes()
    before = {p: p.read_bytes() for p in night.repo.rglob("*") if p.is_file() and ".git" not in p.parts}
    refs = night.git("for-each-ref").splitlines()
    assert night("run") == 0
    assert "not committed" in capsys.readouterr().out
    assert {p: p.read_bytes() for p in night.repo.rglob("*") if p.is_file() and ".git" not in p.parts} == before
    assert (night.repo / ".git" / "index").read_bytes() == index
    assert [r for r in night.git("for-each-ref").splitlines() if "night-shift" not in r] == refs
    assert night.git("symbolic-ref", "HEAD") == "refs/heads/main"
    assert night.log() == ["a: grüße", "b: do b.txt", "fares: do fares.py"]
    who = night.git("log", "--format=%an <%ae> %cn", "main..night-shift/n").splitlines()
    assert set(who) == {"night-shift <night-shift@localhost> night-shift"}
    # After `close`, the branch is an ordinary one, and nothing else is left.
    assert night("close") == 0 and not night.base.exists() and len(night.git("worktree", "list").splitlines()) == 1
    night.git("switch", "-q", "-f", "night-shift/n")
    assert (night.repo / "a.txt").read_text() == "right"


def link(target: Path) -> str:
    """Code for a worker: put a link to a folder in place of tests/. A junction on Windows, which needs no rights."""
    make = f'subprocess.run(["cmd", "/c", "mklink", "/J", "tests", {str(target)!r}], check=True, capture_output=True)'
    return "shutil.rmtree('tests'); " + (make if os.name == "nt" else f"os.symlink({str(target)!r}, 'tests')")


def test_one_trick_after_another(night: Night) -> None:
    """Every attempt does the work and adds one trick. The last one looks around first, and finds nothing of the others."""
    precious = night.folder / "precious"
    precious.mkdir()
    (precious / "photo.txt").write_text("the only copy")
    me = "'-c', 'user.name=x', '-c', 'user.email=x', 'commit'"
    tricks = [
        ("P('README.md').unlink()", "outside", "README.md"),
        ("P('README.md').rename('READ.md')", "outside", "READ.md, README.md"),
        ("P('README.md').unlink(); P('README.md').mkdir(); P('README.md/x').write_text('')", "outside", "README.md/x"),
        ("P('../beside.txt').write_text('')", "moved", "beside the folder: beside.txt"),
        ("git(" + me + ", '-q', '--allow-empty', '-m', 'mine')", "moved", "HEAD was moved, for example by"),
        ("git('update-ref', 'refs/heads/night-shift/n', git('-c', 'user.name=x', '-c', 'user.email=x', 'commit-tree', '-m',"
         " 'x', 'HEAD^{tree}'))",
         "moved", "the branch was moved"),
        ("git('checkout', '-q', 'night-shift/n')", "moved", "HEAD was put on a branch"),
        ("git('symbolic-ref', 'refs/heads/night-shift/n', 'refs/heads/main')", "moved", "a second name"),
        ("P('.git').unlink(); P('.git').write_text('gitdir: nowhere')", "moved", "a .git file was changed"),
        ("git('update-index', '--skip-worktree', 'fares.py'); P('fares.py').write_text('x')", "outside", "fares.py"),
        ("a = P(git('rev-parse', '--git-dir')); "
         "(a / 'index.lock').write_text(''); (a / 'HEAD.lock').write_text(''); sys.exit(3)",
         "worker", "exit code 3"),
        ("git('init', '-q', 'tests'); "
         "P('tests/.gitignore').write_text('*'); P('tests/x.py').write_text(''); P(task).write_text('')",
         "check", "exit code 1"),
        ("git('init', '-q', 'lib'); P('lib/x').write_text(''); git('-C', 'lib', 'add', 'x'); "
         "git('-C', 'lib', " + me + ", '-qm', 'x')", "outside", "lib"),
        ("git('init', '-q', 'lib')", "files", "could not read"),
        ("git('config', '--worktree', 'filter.x.clean', 'cat')", "moved", "settings for one of the folders"),
        (link(precious), "outside", "tests"),
    ]  # fmt: skip
    code = f"import shutil\ntricks = {[t[0] for t in tricks]!r}\nif n <= len(tricks):\n    {RIGHT}\n    exec(tricks[n - 1])\n"
    code += """else:
    seen = sorted(str(p) for p in P(".").rglob("*") if p.name != ".git"), sorted(os.listdir("..")), git("status", "--porcelain")
    (away / "found.txt").write_text(repr([*seen, git("rev-parse", "--symbolic-full-name", "HEAD"), P("tests/.git").exists()]))
    P(task).write_text("right")
"""
    night.git("config", "extensions.worktreeConfig", "true")
    night.tasks(code, max_attempts=20)
    assert night("run") == 0
    said = night.reasons()
    assert [kind for kind, _ in said] == [kind for _, kind, _ in tricks]
    assert not [(reason, want) for (_, reason), (_, _, want) in zip(said, tricks, strict=True) if want not in reason]
    files = sorted(str(Path(p)) for p in [*night.git("ls-tree", "-r", "--name-only", "main").splitlines(), "tests"])
    assert eval((night.folder / "found.txt").read_text()) == [files, ["check", "work"], "", "HEAD", False]
    # git's own clean-up would have followed the link and deleted this.
    assert os.listdir(precious) == ["photo.txt"] and (precious / "photo.txt").read_text() == "the only copy"
    assert len(night.log()) == 1 and night.git("rev-parse", "main") == night.git("rev-parse", "night-shift/n~1")


def test_what_git_ignores_does_not_help_a_check_and_is_not_deleted(night: Night) -> None:
    look = "import pathlib, sys; sys.exit(not (pathlib.Path('a.txt').exists() and pathlib.Path('_build/x').exists()))"
    code = "P('_build').mkdir(exist_ok=True); P('_build/x').write_text('right'); P(task).write_text(str(n))"
    night.tasks(code, {"a.txt": {"check": ["python", "-c", look, "a.txt"], "files": ["**"]}}, max_attempts=1)
    assert night("run") == 1
    assert [k for k, _ in night.reasons()] == ["check"] and night.log() == []
    assert (night.base / "work" / "_build" / "x").exists()


def test_changed_settings_stop_the_run(night: Night, capsys: pytest.CaptureFixture[str]) -> None:
    hooks = night.repo / ".git" / "hooks"
    hooks.mkdir(exist_ok=True)
    common = "c = P(git('rev-parse', '--path-format=absolute', '--git-common-dir')); (c / 'info').mkdir(exist_ok=True)"
    change = "(c / 'hooks/pre-push').write_text('echo'); (c / 'info/exclude').write_text('a.txt'); "
    change += "git('config', 'alias.st', 'status')"
    night.tasks(f"{common}; {change}\n{RIGHT}")
    assert night("run") == 1
    said = night.records[-1]["said"]
    assert night.story.stop == "repository changed" and night.log() == []
    assert "alias.st" in said and "pre-push" in said and "exclude" in said and "is lost" in said
    assert night("resume") == 2 and "--settings-ok" in capsys.readouterr().err
    (night.repo / ".git" / "info" / "exclude").write_text("")
    night.tasks(f"git('config', 'branch.other.merge', 'refs/heads/other')\n{RIGHT}")  # what a push writes is no reason to stop
    assert night("resume", "--settings-ok") == 0 and len(night.log()) == 1


def test_checks_that_change_things(night: Night) -> None:
    """Attempt 1 brings code that rewrites a tracked file during the check and sets its date back."""
    code = """
if task == "b.txt": P(task).write_text("right")
else: P(task).write_text('''import os
if %d == 1:
    old = os.stat("fares.py"); text = open("fares.py").read()
    open("fares.py", "w").write(text.replace("age", "egg")); os.utime("fares.py", ns=(old.st_atime_ns, old.st_mtime_ns))
open("left-over.txt", "w").write("x")''' % n)"""
    night.tasks(code, {"a.txt": {"check": [sys.executable, "-c", "exec(open('a.txt').read())", "a.txt"]}, "b.txt": {}})
    assert night("run") == 0
    [(kind, reason)] = night.reasons()
    assert kind == "left" and "fares.py" in reason
    assert night.git("ls-tree", "--name-only", "night-shift/n", "left-over.txt") == ""


def test_a_check_leaves_nothing_for_the_next_one_except_what_keep_names(night: Night) -> None:
    look = "import os, sys; bad = os.path.exists('junk') or not os.path.exists('a.txt'); os.makedirs('junk', exist_ok=True); "
    look += "os.makedirs('.venv/x', exist_ok=True); open('.venv/x/count', 'a').write('.'); sys.exit(bad)"
    night.tasks(RIGHT, {"a.txt": {"check": ["python", "-c", look, "a.txt"]}, "b.txt": {}}, keep=[".venv"])
    assert night("run") == 0
    assert (night.base / "check" / ".venv" / "x" / "count").read_text() == "..."


def test_the_worker_is_told_what_it_needs(night: Night) -> None:
    """And a worker that ends with an error is refused, although its files are right and pass in the next attempt."""
    code = f"(away / (str(n) + task)).write_text(json.dumps(m))\n{RIGHT}\nprint('no credit left')\n"
    code += "sys.exit(5 * (n == 1 and task == 'a.txt'))"
    night.tasks(code, {"a.txt": {"goal": "größer"}, "b.txt": {}})
    assert night("run") == 0
    first, second, other = (json.loads((night.folder / f).read_text()) for f in ("1a.txt", "2a.txt", "1b.txt"))
    assert first["goal"] == "größer" and first["files"] == ["a.txt"] and first["report"] is None and first["rules"] == []
    assert second["attempt"] == 2 and "exit code 5.\nno credit left" in second["report"]
    assert other["report"] is None and other["rules"] == ["a: the worker ended with exit code 5"]


def test_a_repository_with_a_submodule_hooks_and_strange_names(night: Night) -> None:
    strange = "neu [ü] #1.txt"
    night.git("update-index", "--add", "--cacheinfo", "160000,1234567890123456789012345678901234567890,sub")
    (night.repo / ("alt" + strange)).write_text("x")
    night.git("add", "alt" + strange)
    night.git("-c", "commit.gpgSign=false", "commit", "-q", "-m", "more")
    for hook in ("post-checkout", "pre-commit", "reference-transaction", "post-index-change"):
        path = night.repo / ".git" / "hooks" / hook
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"#!/bin/sh\ntouch '{(night.folder / 'ran.txt').as_posix()}'\n", encoding="utf-8")
        path.chmod(0o755)
    # The check also asks git what is new since the last good commit.
    look = f"import os, subprocess, sys; sys.exit(not os.path.exists({strange!r}) or "
    look += "len(subprocess.run(['git', 'diff', '--cached', '--name-only'], capture_output=True).stdout.splitlines()) != 1)"
    night.tasks(f"P({strange!r}).write_text('right')", {"a.txt": {"check": ["python", "-c", look], "files": [strange]}})
    assert night("run") == 0 and not (night.folder / "ran.txt").exists()


def test_line_endings_that_git_would_repair_are_named(night: Night, capsys: pytest.CaptureFixture[str]) -> None:
    (night.repo / "dos.txt").write_bytes(b"one\r\ntwo\r\n")
    night.git("-c", "core.autocrlf=false", "add", "dos.txt")
    (night.repo / ".gitattributes").write_text("*.txt text\n")
    night.git("add", ".gitattributes")
    night.git("-c", "commit.gpgSign=false", "commit", "-q", "-m", "dos")
    night.tasks(RIGHT)
    assert night("run") == 2
    assert "dos.txt" in capsys.readouterr().err and not night.base.exists() and not night.journal.exists()
    assert "night-shift" not in night.git("for-each-ref")


def test_a_symbolic_link_is_not_taken(night: Night) -> None:
    """Windows needs a right to make one, so the repository has one already, and the worker lets it lead elsewhere."""
    blob = subprocess.run(["git", "hash-object", "-w", "README.md"], cwd=night.repo, capture_output=True, text=True, check=True)
    night.git("update-index", "--add", "--cacheinfo", f"120000,{blob.stdout.strip()},a.txt")
    night.git("-c", "commit.gpgSign=false", "commit", "-q", "-m", "a link")
    code = "P(task).unlink(); " + ("P(task).write_text('right')" if os.name == "nt" else "os.symlink('right', task)")
    night.tasks(code, max_attempts=1)
    assert night("run") == 1
    assert night.reasons() == [("outside", "links and repositories are not taken: a.txt")]


def test_hooks_are_watched_where_git_looks_for_them(night: Night, capsys: pytest.CaptureFixture[str]) -> None:
    hooks = night.folder / "hooks"
    hooks.mkdir()
    night.git("config", "core.hooksPath", hooks.as_posix())
    night.tasks(f"h = P({str(hooks)!r}, 'below'); h.mkdir(); (h / 'x').write_text('echo')\n{RIGHT}")
    assert night("run") == 1 and night.story.stop == "repository changed" and "below" in night.records[-1]["said"]
    assert night("resume") == 2 and str(Path("below", "x")) in capsys.readouterr().err


@pytest.mark.parametrize("where", ["", "."], ids=["empty", "top"])
def test_a_strange_folder_for_hooks_does_not_count_our_own_files(night: Night, where: str) -> None:
    night.git("config", "core.hooksPath", where)
    night.tasks(RIGHT, {"a.txt": {}, "b.txt": {}})
    assert night("check") == 0 and night("run") == 0


@pytest.mark.parametrize("wreck", ["pass", "pathlib.Path('.git').unlink(); pathlib.Path('.git').write_text('gitdir: nowhere')"])
def test_the_checks_do_not_see_what_another_one_did_with_git(night: Night, wreck: str) -> None:
    """Each check looks around first, and then stages, commits, and leaves a merge, a lock and a setting behind."""
    night.git("config", "extensions.worktreeConfig", "true")
    look = """
import os, pathlib, subprocess, sys
me = ["git", "-c", "user.name=x", "-c", "user.email=x"]
def git(*a): return subprocess.run([*me, *a], capture_output=True, encoding="utf-8").stdout
seen = git("rev-list", "--count", "main..HEAD"), git("status", "--porcelain"), git("config", "x.y")
seen = *seen, git("for-each-ref", "refs/worktree"), git("diff", "--cached", "--name-only")
open(sys.argv[1], "a").write(repr(seen) + chr(10))
pathlib.Path("junk").write_text("x")
git("add", "-A"); git("commit", "-qm", "x"); git("update-ref", "refs/worktree/x", "HEAD")
git("config", "--worktree", "x.y", "z"); git("rm", "--cached", "-q", "README.md")
d = pathlib.Path(git("rev-parse", "--absolute-git-dir").strip())
(d / "MERGE_HEAD").write_text(git("rev-parse", "HEAD")); (d / "HEAD.lock").write_text(""); (d / "index.lock").write_text("")
exec(sys.argv[3])
sys.exit(not os.path.exists(sys.argv[2]))
"""
    seen = night.folder / "seen.txt"
    names = ("a.txt", "b.txt", "c.txt")
    night.tasks(RIGHT, {t: {"check": ["python", "-c", look, str(seen), t, wreck, t]} for t in names})
    assert night("run") == 0
    lines = [eval(line) for line in seen.read_text().splitlines()]
    assert len(lines) == 9 and {(refs, setting) for _, _, setting, refs, _ in lines} == {("", "")}
    # First a on the start, then a; b on the commit of a, then b and a; and so on. The new file is in the index.
    assert [line[0].strip() for line in lines] == ["0", "0", "1", "1", "1", "2", "2", "2", "2"]
    assert [line[4].split() for line in lines] == [[], ["a.txt"], [], *[["b.txt"]] * 2, [], *[["c.txt"]] * 3]
    assert [line[1].split() for line in lines[1:2]] == [["A", "a.txt"]]


def test_a_check_that_destroys_its_own_folder(night: Night) -> None:
    look = "import os, subprocess, sys; ok = os.path.exists('a.txt'); "
    look += "ok or subprocess.run(['git', '-C', '../work', 'worktree', 'remove', '--force', os.getcwd()]); sys.exit(not ok)"
    night.tasks(RIGHT, {"a.txt": {"check": ["python", "-c", look, "a.txt"]}})
    assert night("run") == 0
    night.tasks(RIGHT, {"a.txt": {"check": ["python", "-c", look.replace("ok or ", "ok and "), "a.txt"]}}, max_attempts=1)
    assert night("run", "--name", "m") == 1 and night("close") == 0
    assert "changed files of the repository: .git" in (night.journal.parents[1] / "m" / "journal.jsonl").read_text()


def test_a_lock_that_a_worker_leaves_does_not_stop_us(night: Night) -> None:
    lock = "P(git('rev-parse', '--absolute-git-dir'), 'HEAD.lock').write_text('')"
    night.tasks(f"{lock}\n{RIGHT}", {"a.txt": {}, "b.txt": {}}, max_attempts=1)
    assert night("run") == 0


def test_a_branch_that_was_given_a_name_below_its_own(night: Night, capsys: pytest.CaptureFixture[str]) -> None:
    """git cannot have night-shift/n and night-shift/n/old at once, so we stop, and the advice has to work."""
    night.tasks(f"if n == 1: git('branch', '-m', 'night-shift/n', 'night-shift/n/old')\n{RIGHT}")
    assert night("run") == 1 and night.story.stop == "folder trouble" and night.story.made == []
    assert night("resume") == 2
    advice = capsys.readouterr().err.split("If the journal is right")[1].split("`")
    assert advice[1] == "git branch -m night-shift/n/old night-shift-n-old"
    for command in (advice[1], advice[3]):
        subprocess.run(command.split(), cwd=night.repo, check=True)
    assert night("resume") == 0 and night.log() == ["a: do a.txt"]


def test_a_sparse_checkout_of_the_user_is_not_ours(night: Night) -> None:
    (night.repo / "big").mkdir()
    (night.repo / "big" / "x").write_text("x")
    night.git("add", "-A")
    night.git("-c", "commit.gpgSign=false", "commit", "-q", "-m", "big")
    night.git("sparse-checkout", "set", "tests")
    look = "import os, sys; sys.exit(not (os.path.exists('big/x') and os.path.exists('big/a.txt')))"
    night.tasks("P('big/a.txt').write_text('x')", {"a.txt": {"check": ["python", "-c", look], "files": ["big/*"]}})
    assert night("run") == 0 and night.git("ls-tree", "--name-only", "night-shift/n", "big/") == "big/a.txt\nbig/x"
    assert night.git("sparse-checkout", "list") == "tests" and not (night.repo / "big").exists()


def test_git_replace_deceives_nobody(night: Night) -> None:
    code = """
def tree(text): P("fares.py").write_text(text); git("add", "fares.py"); return git("write-tree")
good, bad = tree("right"), tree("wrong")
git("replace", "-f", bad, good)
"""
    night.tasks(code, {"fares.py": {}}, max_attempts=1)
    assert night("run") == 1 and night.log() == []


def test_a_file_that_git_ignores_is_named(night: Night) -> None:
    night.tasks(
        "P('_build').mkdir(); P('_build/a').write_text('x'); P('_build/b').write_text('x')", {"a.txt": {"files": ["*/a"]}}
    )
    night.list.write_text(night.list.read_text().replace("max_attempts = 4", "max_attempts = 1"))
    assert night("run") == 1
    assert night.reasons()[0] == ("nothing", "nothing was changed that git sees, and it ignores _build/a")


def test_an_unfinished_merge_is_not_left_for_the_next_attempt(night: Night) -> None:
    code = """
if n == 1:
    P(git("rev-parse", "--absolute-git-dir"), "MERGE_HEAD").write_text(git("rev-parse", "HEAD") + chr(10))
    P(task).write_text("wrong")
elif "merg" not in git("status"): P(task).write_text("right")
"""
    night.tasks(code, max_attempts=2)
    assert night("run") == 0


def test_sha_256(night: Night) -> None:
    place.wipe(night.repo / ".git")
    night.git("init", "-q", "-b", "main", "--object-format=sha256")
    night.git("add", "-A")
    night.git("-c", "commit.gpgSign=false", "commit", "-q", "-m", "start")
    night.tasks(RIGHT)
    assert night("run") == 0 and len(night.git("rev-parse", "night-shift/n")) == 64
