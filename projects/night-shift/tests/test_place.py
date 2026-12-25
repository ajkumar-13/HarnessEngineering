"""Deleting without following links, and folders that have to be thrown away."""

import os
import stat
import subprocess
from pathlib import Path

import pytest

from conftest import Night
from night_shift.place import GitError, Place, is_link, wipe


def link(at: Path, target: Path) -> None:
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(at), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, at)


def test_wipe_follows_no_link(tmp_path: Path) -> None:
    precious = tmp_path / "precious"
    precious.mkdir()
    (precious / "x").write_text("x")
    link(tmp_path / "direct", precious)
    wipe(tmp_path / "direct")
    deep = tmp_path / "folder" / "deep"
    deep.mkdir(parents=True)
    link(deep / "inside", precious)
    (deep / "read-only").write_text("x")
    os.chmod(deep / "read-only", stat.S_IREAD)
    wipe(tmp_path / "folder")
    assert os.listdir(tmp_path) == ["precious"] and os.listdir(precious) == ["x"]
    link(tmp_path / "dangling", precious)
    wipe(precious)
    assert is_link(tmp_path / "dangling")
    wipe(tmp_path / "dangling")
    (tmp_path / "file").write_text("x")
    os.chmod(tmp_path / "file", stat.S_IREAD)
    wipe(tmp_path / "file")
    wipe(tmp_path / "nothing")
    assert os.listdir(tmp_path) == []


def test_a_folder_that_git_cannot_repair_is_made_again(night: Night, monkeypatch: pytest.MonkeyPatch) -> None:
    fill, calls = Place.fill, []

    def fails_once(self: Place, place: Path, tree: str) -> None:
        calls.append(place.name)
        if len(calls) == 3:  # after the two folders of the start: the first refused attempt
            (place / "junk").write_text("x")
            raise GitError("a file is in use")
        fill(self, place, tree)

    monkeypatch.setattr(Place, "fill", fails_once)
    night.tasks("P('README.md').unlink()\nif n == 2: git('checkout', '--', 'README.md'); P(task).write_text('right')")
    assert night("run") == 0 and calls[2:4] == ["work", "work"]
    assert not (night.base / "work" / "junk").exists() and len(night.log()) == 1
