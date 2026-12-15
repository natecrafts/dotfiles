from pathlib import Path

import pytest

from kitty_session_creator import create_session_file


def test_create_session_file_uses_the_relative_project_label(tmp_path: Path) -> None:
    project = tmp_path / "work" / "api"
    project.mkdir(parents=True)
    sessions = tmp_path / "sessions"

    session_file = create_session_file(project, sessions, label="work/api")

    assert session_file == sessions / "work__api.kitty-session"
    assert session_file.read_text() == f"cd {project}\nlaunch\n"


def test_create_session_file_reuses_the_same_project_file(tmp_path: Path) -> None:
    project = tmp_path / "api"
    project.mkdir()
    sessions = tmp_path / "sessions"
    first = create_session_file(project, sessions, label="api")

    second = create_session_file(project, sessions, label="api")

    assert second == first == sessions / "api.kitty-session"


def test_create_session_file_does_not_overwrite_a_name_collision(
    tmp_path: Path,
) -> None:
    original = tmp_path / "work" / "api"
    original.mkdir(parents=True)
    conflicting = tmp_path / "work__api"
    conflicting.mkdir()
    sessions = tmp_path / "sessions"
    session_file = create_session_file(original, sessions, label="work/api")

    with pytest.raises(ValueError, match="work__api.kitty-session already exists"):
        create_session_file(conflicting, sessions, label="work__api")

    assert session_file.read_text() == f"cd {original}\nlaunch\n"
