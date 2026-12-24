import os
from pathlib import Path

import pytest

from symlinks import check_symlinks, is_valid_repo_relative_path, main


def test_repository_links_are_valid() -> None:
    assert main([]) == 0


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("file.toml", True),
        ("home/.config/file.toml", True),
        ("./file.toml", True),
        ("home/..hidden/file.toml", True),
        ("", False),
        (".", False),
        ("/etc/config", False),
        ("../file.toml", False),
        ("home/../file.toml", False),
    ],
)
def test_repo_relative_path_validation(path: str, expected: bool) -> None:
    assert is_valid_repo_relative_path(Path(path)) is expected


def test_duplicate_destination_blocks_all_creation(tmp_path: Path) -> None:
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    first.touch()
    second.touch()
    links = {
        "first.md": ["other/skill.md", "home/skill.md"],
        "second.md": ["home/skill.md"],
    }

    assert not check_symlinks(tmp_path, links, create=True)
    assert set(tmp_path.iterdir()) == {first, second}


def test_reports_all_missing_links_without_writing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "shared.md"
    source.touch()
    links = {"shared.md": ["one/skill.md", "two/skill.md"]}

    assert not check_symlinks(tmp_path, links, create=False)
    errors = capsys.readouterr().err
    assert (
        "Missing symlink.\n  Source: shared.md\n  Destination: one/skill.md" in errors
    )
    assert "two/skill.md" in errors
    assert list(tmp_path.iterdir()) == [source]


def test_creates_relative_links_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "shared.md").touch()
    links = {"shared.md": ["home/one/skill.md", "home/two/skill.md"]}

    assert check_symlinks(tmp_path, links, create=True)
    output = capsys.readouterr().out
    assert (
        "Created symlink.\n  Source: shared.md\n  Destination: home/one/skill.md"
        in output
    )
    assert os.readlink(tmp_path / "home/one/skill.md") == "../../shared.md"
    assert os.readlink(tmp_path / "home/two/skill.md") == "../../shared.md"
    assert check_symlinks(tmp_path, links, create=False)
    assert check_symlinks(tmp_path, links, create=True)


def test_links_whole_skill_directory_to_multiple_destinations(tmp_path: Path) -> None:
    source = tmp_path / "skills/tutor"
    source.mkdir(parents=True)
    (source / "SKILL.md").touch()
    links = {"skills/tutor": ["one/tutor", "two/skills/tutor"]}

    assert check_symlinks(tmp_path, links, create=True)
    assert os.readlink(tmp_path / "one/tutor") == "../skills/tutor"
    assert os.readlink(tmp_path / "two/skills/tutor") == "../../skills/tutor"
    assert (tmp_path / "one/tutor/SKILL.md").samefile(source / "SKILL.md")
    (source / "guide.md").touch()
    assert (tmp_path / "two/skills/tutor/guide.md").samefile(source / "guide.md")
    assert check_symlinks(tmp_path, links, create=False)
    assert check_symlinks(tmp_path, links, create=True)


def test_does_not_replace_existing_skill_directory(tmp_path: Path) -> None:
    source = tmp_path / "tutor"
    source.mkdir()
    (source / "SKILL.md").touch()
    destination = tmp_path / "home/tutor"
    destination.mkdir(parents=True)
    link = destination / "SKILL.md"
    link.symlink_to("../../tutor/SKILL.md")
    links = {"tutor": ["home/tutor"]}

    assert not check_symlinks(tmp_path, links, create=True)
    assert not destination.is_symlink()
    assert os.readlink(link) == "../../tutor/SKILL.md"


def test_missing_source_blocks_creation(tmp_path: Path) -> None:
    links = {"missing.md": ["home/skill.md"]}
    assert not check_symlinks(tmp_path, links, create=True)
    assert list(tmp_path.iterdir()) == []


def test_file_conflict_blocks_all_creation(tmp_path: Path) -> None:
    (tmp_path / "shared.md").touch()
    existing = tmp_path / "existing.md"
    existing.write_text("keep")
    links = {"shared.md": ["another/skill.md", "existing.md"]}

    assert not check_symlinks(tmp_path, links, create=True)
    assert existing.read_text() == "keep"
    assert not (tmp_path / "another").exists()


@pytest.mark.parametrize("target", ["missing.md", "./shared.md", "absolute"])
def test_never_repairs_incorrect_link(
    tmp_path: Path, target: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "shared.md"
    source.touch()
    if target == "absolute":
        target = str(source)
    link = tmp_path / "skill.md"
    link.symlink_to(target)
    links = {"shared.md": ["skill.md"]}

    assert not check_symlinks(tmp_path, links, create=False)
    assert not check_symlinks(tmp_path, links, create=True)
    errors = capsys.readouterr().err
    assert "Incorrect symlink.\n  Source: shared.md\n  Destination: skill.md" in errors
    assert f"  Actual target: {target}" in errors
    assert os.readlink(link) == target


def test_rejects_symlink_parent(tmp_path: Path) -> None:
    (tmp_path / "shared.md").touch()
    other = tmp_path / "other"
    other.mkdir()
    (tmp_path / "home").symlink_to(other)
    links = {"shared.md": ["home/skills/skill.md"]}

    assert not check_symlinks(tmp_path, links, create=True)
    assert list(other.iterdir()) == []


def test_rejects_link_also_needed_as_parent(tmp_path: Path) -> None:
    (tmp_path / "shared.md").touch()
    links = {"shared.md": ["skill", "skill/info.md"]}

    assert not check_symlinks(tmp_path, links, create=True)
    assert not (tmp_path / "skill").exists()
