import signal
import subprocess
from pathlib import Path

import project_picker


def test_get_repositories_sorts_repos_and_worktrees(tmp_path: Path) -> None:
    (tmp_path / "regular project" / ".git").mkdir(parents=True)
    worktree_path = tmp_path / "linked worktree"
    worktree_path.mkdir()
    (worktree_path / ".git").touch()
    (tmp_path / "not a repo").mkdir()

    assert project_picker.get_repositories(tmp_path) == [
        "linked worktree",
        "regular project",
    ]


def test_get_repositories_includes_the_search_root(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()

    assert project_picker.get_repositories(tmp_path) == ["."]


def test_get_repositories_does_not_scan_git_metadata(tmp_path: Path) -> None:
    (tmp_path / "repo" / ".git" / "metadata" / ".git").mkdir(parents=True)

    assert project_picker.get_repositories(tmp_path) == ["repo"]


def test_get_repositories_stops_after_four_levels(tmp_path: Path) -> None:
    worktree = tmp_path / "team/api/worktrees/feature"
    worktree.mkdir(parents=True)
    (worktree / ".git").touch()
    (worktree / "nested/.git").mkdir(parents=True)

    assert project_picker.get_repositories(tmp_path) == ["team/api/worktrees/feature"]


def test_pick_repository_round_trips_a_path_with_spaces() -> None:
    def select_repository(rows: bytes) -> subprocess.CompletedProcess[bytes]:
        assert rows == b"team/my project\0other/repo\0"
        return subprocess.CompletedProcess(["fzf"], 0, stdout=b"team/my project\0")

    selected = project_picker.pick_repository(
        ["team/my project", "other/repo"], run_picker=select_repository
    )

    assert selected == "team/my project"


def test_pick_repository_returns_none_on_interrupt() -> None:
    def interrupt_fzf(_rows: bytes) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(["fzf"], 128 + signal.SIGINT, stdout=b"")

    selected = project_picker.pick_repository(["team/repo"], run_picker=interrupt_fzf)

    assert selected is None
