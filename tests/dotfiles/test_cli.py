from pathlib import Path

import pytest
from filesystem import (
    Directory,
    File,
    FileSystemState,
    Symlink,
    create_filesystem,
    read_filesystem,
)

from dotfiles import main


def test_rejects_empty_source_instead_of_installing_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_dir.mkdir()
    (src_dir / "settings.toml").touch()
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()
    monkeypatch.chdir(src_dir)

    assert main(["", "--dest-dir", str(dest_dir)]) == 1
    assert "Source path must not be empty" in capsys.readouterr().out
    assert list(dest_dir.iterdir()) == []


def test_rejects_empty_destination_instead_of_writing_to_current_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_dir.mkdir()
    (src_dir / "settings.toml").touch()
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()
    monkeypatch.chdir(dest_dir)

    assert main([str(src_dir), "--dest-dir", ""]) == 1
    assert "Destination path must not be empty" in capsys.readouterr().out
    assert list(dest_dir.iterdir()) == []


def test_install_names_src_path_that_is_not_a_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_file = tmp_path / "source.txt"
    src_file.touch()
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()

    assert main([str(src_file), "--dest-dir", str(dest_dir)]) == 1
    captured = capsys.readouterr()
    assert f"Source path is not a directory: {src_file}" in captured.out


def test_install_names_dest_path_that_is_not_a_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_dir.mkdir()
    dest_file = tmp_path / "destination.txt"
    dest_file.touch()

    assert main([str(src_dir), "--dest-dir", str(dest_file)]) == 1
    captured = capsys.readouterr()
    assert f"Destination path is not a directory: {dest_file}" in captured.out


def test_install_rejects_dest_dir_equal_to_src_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first_src_dir = tmp_path / "first"
    overlapping_src_dir = tmp_path / "overlapping"
    first_src_dir.mkdir()
    overlapping_src_dir.mkdir()
    args = [
        str(first_src_dir),
        str(overlapping_src_dir),
        "--dest-dir",
        str(overlapping_src_dir),
    ]

    assert main(args) == 1
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.splitlines()[0] == (
        f"FAIL: Destination directory {overlapping_src_dir} must be outside "
        f"source directory {overlapping_src_dir}."
    )


def test_install_rejects_dest_dir_inside_src_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first_src_dir = tmp_path / "first"
    overlapping_src_dir = tmp_path / "overlapping"
    dest_dir = overlapping_src_dir / "nested"
    first_src_dir.mkdir()
    overlapping_src_dir.mkdir()
    dest_dir.mkdir()
    args = [
        str(first_src_dir),
        str(overlapping_src_dir),
        "--dest-dir",
        str(dest_dir),
    ]

    assert main(args) == 1
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.splitlines()[0] == (
        f"FAIL: Destination directory {dest_dir} must be outside "
        f"source directory {overlapping_src_dir}."
    )


def test_rejects_nested_destination_with_two_leading_slashes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    dest_dir = src_dir / "output"
    dest_dir.mkdir(parents=True)
    (src_dir / "settings.toml").touch()
    alternate_dest = f"/{dest_dir}"

    assert main([str(src_dir), "--dest-dir", alternate_dest]) == 1
    assert "must be outside source directory" in capsys.readouterr().out
    assert list(dest_dir.iterdir()) == []


def test_rejects_duplicate_sources_after_normalizing_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_dir.mkdir()
    (src_dir / "settings.toml").touch()
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()
    duplicate = f"{src_dir}/../source"

    assert main([str(src_dir), duplicate, "--dest-dir", str(dest_dir)]) == 1
    output = capsys.readouterr().out
    assert "Duplicate source" in output
    assert str(src_dir) in output
    assert duplicate in output
    assert list(dest_dir.iterdir()) == []


def test_rejects_nested_sources_even_when_child_is_supplied_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    parent = tmp_path / "source"
    child = parent / "nested"
    child.mkdir(parents=True)
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()

    assert main([str(child), str(parent), "--dest-dir", str(dest_dir)]) == 1
    output = capsys.readouterr().out
    assert "Nested source" in output
    assert str(child) in output
    assert str(parent) in output
    assert list(dest_dir.iterdir()) == []


def test_rejects_symlinks_at_both_directory_roots(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings.toml": File(),
        "source-link": Symlink("source"),
        "destination": Directory(),
        "destination-link": Symlink("destination"),
    }
    create_filesystem(tmp_path, initial_state)
    src_link = tmp_path / "source-link"
    dest_link = tmp_path / "destination-link"

    assert main([str(src_link), "--dest-dir", str(dest_link)]) == 1
    output = capsys.readouterr().out
    assert f"{src_link} is a symlink" in output
    assert f"{dest_link} is a symlink" in output
    assert read_filesystem(tmp_path) == initial_state


def test_dry_run_rejects_intermediate_symlinks_before_collapsing_parent_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "source").mkdir()
    (tmp_path / "destination").mkdir()
    (tmp_path / "other").mkdir()
    src_link = tmp_path / "source-parent-link"
    src_link.symlink_to("other", target_is_directory=True)
    dest_link = tmp_path / "dest-parent-link"
    dest_link.symlink_to(".", target_is_directory=True)
    args = [
        str(src_link / ".." / "source"),
        "--dest-dir",
        str(dest_link / "destination"),
        "--dry-run",
    ]

    assert main(args) == 1
    output = capsys.readouterr().out
    assert f"{src_link} is a symlink" in output
    assert f"{dest_link} is a symlink" in output


def test_rejects_symlink_in_default_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_dir.mkdir()
    (tmp_path / "home").mkdir()
    home_link = tmp_path / "home-link"
    home_link.symlink_to("home", target_is_directory=True)
    monkeypatch.setenv("HOME", str(home_link))

    assert main([str(src_dir)]) == 1
    assert f"{home_link} is a symlink" in capsys.readouterr().out


def test_reports_all_invalid_arguments_before_inspecting_source_entries(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_dir.mkdir()
    (src_dir / "broken-link").symlink_to("missing.txt")
    first = tmp_path / "missing-first"
    second = tmp_path / "missing-second"
    dest_dir = tmp_path / "missing-destination"
    args = [
        str(first),
        str(src_dir),
        str(second),
        "--dest-dir",
        str(dest_dir),
    ]

    assert main(args) == 1
    output = capsys.readouterr().out
    assert f"Source path is not a directory: {first}" in output
    assert f"Source path is not a directory: {second}" in output
    assert f"Destination path is not a directory: {dest_dir}" in output
    assert "broken-link" not in output


def test_dry_run_reports_files_and_source_symlinks_but_not_shared_directories(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first_src_dir = tmp_path / "first"
    second_src_dir = tmp_path / "second"
    (first_src_dir / ".config").mkdir(parents=True)
    (second_src_dir / ".config").mkdir(parents=True)
    settings_file = first_src_dir / ".config/settings.toml"
    settings_file.touch()
    themes_dir = tmp_path / "themes"
    themes_dir.mkdir()
    themes_link = second_src_dir / ".config/themes-link"
    themes_link.symlink_to(themes_dir, target_is_directory=True)
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()
    args = [
        str(first_src_dir),
        str(second_src_dir),
        "--dest-dir",
        str(dest_dir),
        "--dry-run",
    ]

    assert main(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert set(lines) == {
        f"{settings_file} -> {dest_dir}/.config/settings.toml ... WOULD_CREATE",
        f"{themes_link} -> {dest_dir}/.config/themes-link ... WOULD_CREATE",
    }
    assert list(dest_dir.iterdir()) == []


def test_install_creates_empty_directories_silently(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    (src_dir / "empty").mkdir(parents=True)
    dest_dir = tmp_path / "destination"
    dest_dir.mkdir()

    assert main([str(src_dir), "--dest-dir", str(dest_dir)]) == 0
    assert (dest_dir / "empty").is_dir()
    assert capsys.readouterr().out == ""


def test_install_creates_relative_symlink_to_src_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    src_config_dir = src_dir / ".config"
    dest_dir = tmp_path / "destination"
    src_config_dir.mkdir(parents=True)
    dest_dir.mkdir()
    settings_file = src_config_dir / "settings.toml"
    settings_file.touch()
    dest_link = dest_dir / ".config" / "settings.toml"

    assert main([str(src_dir), "--dest-dir", str(dest_dir)]) == 0
    assert dest_link.readlink() == Path("../../source/.config/settings.toml")
    assert capsys.readouterr().out == f"{settings_file} -> {dest_link} ... SUCCESS\n"


def test_install_hides_correct_existing_symlink_by_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    src_dir.mkdir()
    dest_dir.mkdir()
    settings_file = src_dir / "settings.toml"
    settings_file.touch()
    dest_link = dest_dir / "settings.toml"
    dest_link.symlink_to("../source/settings.toml")

    assert main([str(src_dir), "--dest-dir", str(dest_dir)]) == 0
    assert capsys.readouterr().out == ""
    assert dest_link.readlink() == Path("../source/settings.toml")


def test_install_verbose_reports_correct_existing_symlink_as_already_linked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    src_dir.mkdir()
    dest_dir.mkdir()
    settings_file = src_dir / "settings.toml"
    settings_file.touch()
    dest_link = dest_dir / "settings.toml"
    dest_link.symlink_to("../source/settings.toml")

    assert main([str(src_dir), "--dest-dir", str(dest_dir), "--verbose"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"{settings_file} -> {dest_link} ... ALREADY_LINKED",
    ]
    assert dest_link.readlink() == Path("../source/settings.toml")


def test_dry_run_hides_already_linked_symlink_and_shows_new_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    src_dir.mkdir()
    dest_dir.mkdir()
    existing_file = src_dir / "existing.toml"
    existing_file.touch()
    (dest_dir / "existing.toml").symlink_to("../source/existing.toml")
    new_file = src_dir / "new.toml"
    new_file.touch()

    assert main([str(src_dir), "--dest-dir", str(dest_dir), "--dry-run"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"{new_file} -> {dest_dir}/new.toml ... WOULD_CREATE",
    ]


def test_dry_run_reports_conflicts_without_changing_the_tree(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings": File(),
        "source/cache": Directory(),
        "source/config-dir": Directory(),
        "source/editor.toml": File(),
        "source/notes.txt": File(),
        "destination": Directory(),
        "destination/settings": Directory(),
        "destination/cache": File(),
        "destination/config-dir": Symlink("../source/config-dir"),
        "destination/editor.toml": Symlink("other.toml"),
        "destination/notes.txt": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"

    assert main([str(src_dir), "--dest-dir", str(dest_dir), "--dry-run"]) == 1
    output = capsys.readouterr().out
    assert "Cannot create a symlink. The destination is a directory." in output
    assert "Cannot create a directory. The destination is a file." in output
    assert "The destination must be a directory. It is a symlink." in output
    assert "The destination is already a symlink with a different target." in output
    assert "Destination already exists." in output
    assert read_filesystem(tmp_path) == initial_state


def test_dry_run_reports_invalid_sources_even_below_a_destination_conflict(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings": Directory(),
        "source/settings/broken-link": Symlink("../missing.toml"),
        "source/settings/nested": Directory(),
        "source/settings/nested/editor.toml": File(),
        "source/circular-link": Symlink("circular-link"),
        "destination": Directory(),
        "destination/settings": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    args = [str(src_dir), "--dest-dir", str(dest_dir), "--dry-run", "-v"]

    assert main(args) == 1
    output = capsys.readouterr().out
    blocked = src_dir / "settings/nested"
    blocked_dest = dest_dir / "settings/nested"
    assert (
        "FAIL: Cannot create a directory. The destination is a file.\n"
        f"  Source: {src_dir}/settings\n"
        f"  Destination: {dest_dir}/settings\n"
    ) in output
    assert f"  Destination: {blocked_dest}\n" not in output
    assert f"{blocked} -> {blocked_dest} ..." not in output
    assert f"{blocked}/editor.toml -> {blocked_dest}/editor.toml ... NOT_RUN" in output
    assert (
        "FAIL: The source is a symlink. Its target does not exist.\n"
        f"  Source: {src_dir}/settings/broken-link\n"
        "  Target: ../missing.toml\n"
        f"  Resolved target: {src_dir.resolve()}/missing.toml\n"
        f"  Destination: {dest_dir}/settings/broken-link\n"
    ) in output
    assert str(src_dir / "circular-link") in output
    assert "The chain is too long or circular." in output
    assert read_filesystem(tmp_path) == initial_state


def test_validation_failure_hides_not_run_entries_by_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    src_dir.mkdir()
    dest_dir.mkdir()
    (src_dir / "valid.toml").touch()
    (src_dir / "broken-link").symlink_to("missing.toml")

    assert main([str(src_dir), "--dest-dir", str(dest_dir)]) == 1
    output = capsys.readouterr().out
    assert "FAIL: The source is a symlink." in output
    assert "NOT_RUN" not in output


def test_reports_both_sources_claiming_the_same_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    dest_dir = tmp_path / "destination"
    first_dir.mkdir()
    second_dir.mkdir()
    dest_dir.mkdir()
    (first_dir / "settings.toml").touch()
    (second_dir / "settings.toml").touch()

    args = [str(first_dir), str(second_dir), "--dest-dir", str(dest_dir)]
    assert main(args) == 1
    output = capsys.readouterr().out
    assert str(first_dir / "settings.toml") in output
    assert str(second_dir / "settings.toml") in output
    assert str(dest_dir / "settings.toml") in output
    assert "Multiple sources claim this path." in output


def test_usage_errors_still_go_to_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "the following arguments are required: SRC_DIR" in captured.err
