import json
from pathlib import Path

from pytest import CaptureFixture

import project_finder


def test_main_prints_sorted_projects_as_json(
    tmp_path: Path, capsys: CaptureFixture[str]
) -> None:
    root_path = tmp_path.resolve()
    (root_path / "team/apps/my project/.git").mkdir(parents=True)
    worktree = root_path / "org/repo/worktrees/linked worktree"
    worktree.mkdir(parents=True)
    (worktree / ".git").touch()
    (worktree / "nested/.git").mkdir(parents=True)
    (root_path / ".git/metadata/.git").mkdir(parents=True)

    assert project_finder.main(["--root", str(root_path)]) == 0

    captured = capsys.readouterr()
    assert json.loads(captured.out) == [
        {"path": str(root_path), "label": "."},
        {"path": str(worktree), "label": "org/repo/worktrees/linked worktree"},
        {
            "path": str(root_path / "team/apps/my project"),
            "label": "team/apps/my project",
        },
    ]
    assert captured.err == ""


def test_main_prints_empty_array_for_root_without_repositories(
    tmp_path: Path, capsys: CaptureFixture[str]
) -> None:
    assert project_finder.main(["--root", str(tmp_path)]) == 0

    captured = capsys.readouterr()
    assert captured.out == "[]\n"
    assert captured.err == ""


def test_main_reports_invalid_root_on_stderr(
    tmp_path: Path, capsys: CaptureFixture[str]
) -> None:
    missing_root = tmp_path.resolve() / "missing"

    assert project_finder.main(["--root", str(missing_root)]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"project_finder: --root {missing_root} is not a directory\n"
