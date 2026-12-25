from pathlib import Path

import pytest

from night_shift.tasks import EXAMPLE, ListError, allows, load, parse

RUN = '[run]\nworker = ["w"]\n'
TASK = '[[task]]\nid = "a"\ngoal = "g"\ncheck = ["c"]\nfiles = ["f"]\n'
HERE = Path("/lists")


def test_the_example_is_a_list() -> None:
    plan = parse(EXAMPLE, HERE)
    assert [t.id for t in plan.tasks] == ["greeting", "farewell"] and plan.worker[-1].endswith("/lists/worker.py")
    assert (plan.max_attempts, plan.max_minutes, plan.max_dollars) == (3, 480, None)


def test_values_and_defaults() -> None:
    plan = parse(RUN + 'max_dollars = 2\nkeep = ["./.venv/"]\n' + TASK, HERE)
    assert plan.max_dollars == 2 and plan.keep == (".venv",) and plan.check_timeout == 300


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("[run", "not valid TOML"),
        (TASK, "needs a section [run]"),
        (RUN, "at least one [[task]]"),
        (RUN + '[task]\nid = "a"\n', "two brackets"),
        (RUN + "max_dolars = 5\n" + TASK, "Did you mean 'max_dollars'"),
        (RUN + TASK + "colour = 1\n", "unknown key 'colour'"),
        ("speed = 1\n" + RUN + TASK, "the list has an unknown key"),
        (TASK + "[run]\nmax_attempts = 2\n", "worker in [run] has to be a list"),
        (TASK + '[run]\nworker = "python w.py"\n', "worker in [run] has to be a list"),
        (RUN + TASK.replace('["c"]', "[]"), "check in task 'a'"),
        (RUN + TASK.replace('"a"', '"A b"'), "small letters"),
        (RUN + TASK.replace('id = "a"\n', ""), "task number 1"),
        (RUN + TASK.replace('"g"', '" "'), "needs a goal"),
        (RUN + TASK + TASK, "Two tasks have the id 'a'"),
        (RUN + TASK + 'needs = ["b"]\n', "there is no such task"),
        (RUN + TASK + 'needs = ["a"]\n', "a needs a"),
        (RUN + TASK.replace('"f"', '"../f"'), "without .."),
        (RUN + TASK.replace('"f"', '"/f"'), "without .."),
        (RUN + TASK.replace('"f"', "'d\\f'"), "with /"),
        (RUN + 'keep = ["*"]\n' + TASK, "plain folder names"),
        (RUN + 'keep = [".git"]\n' + TASK, "plain folder names"),
        *[(RUN + f"max_attempts = {v}\n" + TASK, "max_attempts in [run] is") for v in ("0", "-1", "1.5", "true", '"3"', "nan")],
        *[
            (RUN + f"max_minutes = {v}\n" + TASK, "max_minutes in [run] is")
            for v in ("0", "-0.5", "nan", "inf", "true", "1e300")
        ],
        *[(RUN + f"max_dollars = {v}\n" + TASK, "max_dollars in [run] is") for v in ("0", "-1", "nan", "inf", "false")],
        (RUN + "worker_timeout = 0\n" + TASK, "worker_timeout in [run] is"),
        (RUN + "check_timeout = -3\n" + TASK, "check_timeout in [run] is"),
    ],
)
def test_a_wrong_list_says_what_to_change(text: str, said: str) -> None:
    with pytest.raises(ListError) as error:
        parse(text, HERE)
    assert said in str(error.value)


def chain(**needs: str) -> str:
    return RUN + "".join(TASK.replace('"a"', f'"{t}"') + (f'needs = ["{n}"]\n' if n else "") for t, n in needs.items())


def test_needs_decide_the_order_and_a_circle_is_named() -> None:
    assert [t.id for t in parse(chain(a="c", b="", c="", d="a"), HERE).tasks] == ["b", "c", "a", "d"]
    with pytest.raises(ListError, match=r"b needs c needs b"):
        parse(chain(a="b", b="c", c="b"), HERE)


@pytest.mark.parametrize(
    ("glob", "path", "good"),
    [
        ("src/*.py", "src/a.py", True),
        ("src/*.py", "src/b/a.py", False),
        ("src/**", "src/b/a.py", True),
        ("src/", "src/b/a.py", True),
        ("src", "src/a.py", False),
        ("**/a.py", "a.py", True),
        ("**/a.py", "x/y/a.py", True),
        ("**/a.py", "x/ba.py", False),
        ("a?.py", "a1.py", True),
        ("a?.py", "a/.py", False),
        ("app/[id].tsx", "app/[id].tsx", True),
        ("app/[id].tsx", "app/i.tsx", False),
        ("a.py", "aXpy", False),
        ("a.py", "A.py", False),
        ("a.py", "a.py\n", False),
    ],
)
def test_globs(glob: str, path: str, good: bool) -> None:
    assert allows((glob,), path) is good


def test_files_that_cannot_be_read(tmp_path: Path) -> None:
    with pytest.raises(ListError, match="night-shift init"):
        load(tmp_path / "none.toml")
    (tmp_path / "x").write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ListError, match="UTF-8"):
        load(tmp_path / "x")
    (tmp_path / "bom").write_text(RUN + TASK, encoding="utf-8-sig")
    assert load(tmp_path / "bom")[1].tasks[0].id == "a"
