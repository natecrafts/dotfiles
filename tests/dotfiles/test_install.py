import os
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

from dotfiles import find_source_error, install


def test_installs_relative_links_and_empty_directories(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/.config": Directory(),
        "source/.config/settings.toml": File("theme = 'dark'"),
        "source/empty": Directory(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/.config": Directory(),
        "destination/.config/settings.toml": Symlink(
            "../../source/.config/settings.toml"
        ),
        "destination/empty": Directory(),
    }


def test_dry_run_leaves_filesystem_unchanged(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/.config": Directory(),
        "source/.config/settings.toml": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=True,
    )

    assert result
    assert read_filesystem(tmp_path) == initial_state


def test_links_to_src_directory_symlink_without_traversing_it(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "config-dir": Directory(),
        "config-dir/settings.toml": File(),
        "source": Directory(),
        "source/config-dir-link": Symlink("../config-dir"),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/config-dir-link": Symlink("../source/config-dir-link"),
    }


def test_repeated_install_of_shared_directory_is_idempotent(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "first": Directory(),
        "first/.config": Directory(),
        "first/.config/editor.toml": File(),
        "second": Directory(),
        "second/.config": Directory(),
        "second/.config/terminal.toml": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)
    src_dirs = (tmp_path / "first", tmp_path / "second")
    dest_dir = tmp_path / "destination"
    expected_state = {
        **initial_state,
        "destination/.config": Directory(),
        "destination/.config/editor.toml": Symlink("../../first/.config/editor.toml"),
        "destination/.config/terminal.toml": Symlink(
            "../../second/.config/terminal.toml"
        ),
    }

    assert install(
        src_dirs=src_dirs,
        dest_dir=dest_dir,
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )
    assert read_filesystem(tmp_path) == expected_state
    assert install(
        src_dirs=src_dirs,
        dest_dir=dest_dir,
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )
    assert read_filesystem(tmp_path) == expected_state


def test_merges_shared_directories_without_changing_unrelated_files(
    tmp_path: Path,
) -> None:
    initial_state: FileSystemState = {
        "first": Directory(),
        "first/.config": Directory(),
        "first/.config/editor.toml": File(),
        "second": Directory(),
        "second/.config": Directory(),
        "second/.config/terminal.toml": File(),
        "destination": Directory(),
        "destination/.config": Directory(),
        "destination/.config/personal.toml": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "first", tmp_path / "second"),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/.config/editor.toml": Symlink("../../first/.config/editor.toml"),
        "destination/.config/terminal.toml": Symlink(
            "../../second/.config/terminal.toml"
        ),
    }


def test_ignores_only_literal_repo_relative_paths(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/README.md": File(),
        "source/notes[1].txt": File(),
        "source/notes1.txt": File(),
        "source/cache": Directory(),
        "source/cache/data.txt": File(),
        "source/nested": Directory(),
        "source/nested/README.md": File(),
        "source/nested/cache": Directory(),
        "source/nested/cache/data.txt": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths={
            "source/README.md",
            "source/notes[1].txt",
            "source/nested/cache",
            "cache/data.txt",
        },
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/notes1.txt": Symlink("../source/notes1.txt"),
        "destination/cache": Directory(),
        "destination/cache/data.txt": Symlink("../../source/cache/data.txt"),
        "destination/nested": Directory(),
        "destination/nested/README.md": Symlink("../../source/nested/README.md"),
    }


def test_exclusion_applies_to_only_one_source_in_a_shared_directory(
    tmp_path: Path,
) -> None:
    initial_state: FileSystemState = {
        "first": Directory(),
        "first/.config": Directory(),
        "first/.config/settings.toml": File(),
        "second": Directory(),
        "second/.config": Directory(),
        "second/.config/settings.toml": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "first", tmp_path / "second"),
        dest_dir=tmp_path / "destination",
        excluded_paths={"first/.config/settings.toml"},
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/.config": Directory(),
        "destination/.config/settings.toml": Symlink(
            "../../second/.config/settings.toml"
        ),
    }


def test_explicitly_excluded_source_prevents_other_installs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "home": Directory(),
        "home/private": Directory(),
        "home/private/notes.txt": File(),
        "other": Directory(),
        "other/editor.toml": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "home/private", tmp_path / "other"),
        dest_dir=tmp_path / "destination",
        excluded_paths={"home/private"},
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    output = capsys.readouterr().out
    assert str(tmp_path / "home/private") in output
    assert "ignore.excluded_paths" in output
    assert "notes.txt" not in output
    assert read_filesystem(tmp_path) == initial_state


def test_dry_run_rejects_source_below_excluded_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "home": Directory(),
        "home/private": Directory(),
        "home/private/work": Directory(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "home/private/work",),
        dest_dir=tmp_path / "destination",
        excluded_paths={"home/private"},
        repo_root=tmp_path,
        dry_run=True,
    )

    assert not result
    output = capsys.readouterr().out
    assert str(tmp_path / "home/private/work") in output
    assert "'home/private'" in output
    assert read_filesystem(tmp_path) == initial_state


def test_exclusions_do_not_match_sources_outside_the_repo(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "repo": Directory(),
        "external": Directory(),
        "external/README.md": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "external",),
        dest_dir=tmp_path / "destination",
        excluded_paths={"README.md"},
        repo_root=tmp_path / "repo",
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/README.md": Symlink("../external/README.md"),
    }


def test_exclusions_match_symlinks_by_name_not_referent(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/excluded.txt": File(),
        "source/keep.txt": File(),
        "source/directory": Directory(),
        "source/directory/child.txt": File(),
        "source/file-link": Symlink("keep.txt"),
        "source/directory-link": Symlink("directory"),
        "source/dangling-link": Symlink("missing.txt"),
        "source/keep-file-link": Symlink("excluded.txt"),
        "destination": Directory(),
        "destination/excluded.txt": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths={
            "source/excluded.txt",
            "source/directory",
            "source/file-link",
            "source/directory-link",
            "source/dangling-link",
        },
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == {
        **initial_state,
        "destination/keep-file-link": Symlink("../source/keep-file-link"),
        "destination/keep.txt": Symlink("../source/keep.txt"),
    }


def test_preserves_relative_link_to_valid_src_link(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "settings.toml": File(),
        "source": Directory(),
        "source/file-link": Symlink("../settings.toml"),
        "destination": Directory(),
        "destination/file-link": Symlink("../source/file-link"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_absolute_dest_link_to_valid_src_link(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "settings.toml": File(),
        "source": Directory(),
        "source/file-link": Symlink("../settings.toml"),
        "destination": Directory(),
        "destination/file-link": Symlink(str(tmp_path / "source/file-link")),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_equivalent_relative_dest_link_with_extra_dot(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/editor.toml": File(),
        "destination": Directory(),
        "destination/editor.toml": Symlink("../source/./editor.toml"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_reports_missing_source_path(tmp_path: Path) -> None:
    assert find_source_error(tmp_path / "missing.txt") == "Source path is missing."


def test_reports_file_in_place_of_directory_in_symlink_target(tmp_path: Path) -> None:
    (tmp_path / "settings.txt").touch()
    link = tmp_path / "settings-link"
    link.symlink_to("settings.txt/editor.toml")

    assert find_source_error(link) == (
        "The source is a symlink. The target path uses a file as a directory.\n"
        "  Target: settings.txt/editor.toml\n"
        f"  Resolved target: {tmp_path.resolve()}/settings.txt/editor.toml"
    )


def test_dangling_src_link_prevents_all_changes_even_if_already_linked(
    tmp_path: Path,
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/editor.toml": File(),
        "source/dangling-link": Symlink("missing.txt"),
        "destination": Directory(),
        "destination/dangling-link": Symlink("../source/dangling-link"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_circular_src_links(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/first-link": Symlink("second-link"),
        "source/second-link": Symlink("first-link"),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_link_to_inaccessible_file(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "private": Directory(),
        "private/settings.toml": File(),
        "source": Directory(),
        "source/file-link": Symlink("../private/settings.toml"),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)
    private_dir = tmp_path / "private"
    private_dir.chmod(0)
    try:
        if os.access(private_dir, os.X_OK):
            pytest.skip("Current user can bypass directory permissions")
        result = install(
            src_dirs=(tmp_path / "source",),
            dest_dir=tmp_path / "destination",
            excluded_paths=set(),
            repo_root=tmp_path,
            dry_run=False,
        )
    finally:
        private_dir.chmod(0o700)

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_fifo_without_opening_it(tmp_path: Path) -> None:
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    src_dir.mkdir()
    dest_dir.mkdir()
    fifo = src_dir / "events.fifo"
    os.mkfifo(fifo)
    (src_dir / "settings.toml").touch()

    result = install(
        src_dirs=(src_dir,),
        dest_dir=dest_dir,
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert fifo.is_fifo()
    assert list(dest_dir.iterdir()) == []


def test_rejects_symlink_to_fifo_outside_source_directory(tmp_path: Path) -> None:
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    src_dir.mkdir()
    dest_dir.mkdir()
    fifo = tmp_path / "events.fifo"
    os.mkfifo(fifo)
    fifo_link = src_dir / "fifo-link"
    fifo_link.symlink_to("../events.fifo")

    result = install(
        src_dirs=(src_dir,),
        dest_dir=dest_dir,
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert fifo.is_fifo()
    assert fifo_link.readlink() == Path("../events.fifo")
    assert list(dest_dir.iterdir()) == []


def test_rejects_dest_link_with_trailing_slash_after_file_name(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings.toml": File(),
        "destination": Directory(),
        "destination/settings.toml": Symlink("../source/settings.toml/"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_inaccessible_destination_does_not_hide_other_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/a-new.txt": File(),
        "source/locked": Directory(),
        "source/locked/editor.toml": File(),
        "source/z-existing.txt": File(),
        "destination": Directory(),
        "destination/locked": Directory(),
        "destination/z-existing.txt": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    locked = dest_dir / "locked"
    locked.chmod(0)
    try:
        if os.access(locked, os.X_OK):
            pytest.skip("Current user can bypass directory permissions")
        result = install(
            src_dirs=(src_dir,),
            dest_dir=dest_dir,
            excluded_paths=set(),
            repo_root=tmp_path,
            dry_run=False,
            verbose=True,
        )
    finally:
        locked.chmod(0o700)

    assert not result
    output = capsys.readouterr().out
    assert f"{dest_dir}/a-new.txt ... NOT_RUN" in output
    assert f"  Destination: {locked}/editor.toml" in output
    assert "FAIL: Cannot inspect destination" in output
    assert f"  Destination: {dest_dir}/z-existing.txt" in output
    assert read_filesystem(tmp_path) == initial_state


def test_dry_run_does_not_predict_write_permissions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings.toml": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)
    src_dir = tmp_path / "source"
    dest_dir = tmp_path / "destination"
    dest_dir.chmod(0o500)
    try:
        if os.access(dest_dir, os.W_OK):
            pytest.skip("Current user can bypass directory permissions")
        assert install(
            src_dirs=(src_dir,),
            dest_dir=dest_dir,
            excluded_paths=set(),
            repo_root=tmp_path,
            dry_run=True,
        )
        assert "WOULD_CREATE" in capsys.readouterr().out
        assert read_filesystem(tmp_path) == initial_state
        assert not install(
            src_dirs=(src_dir,),
            dest_dir=dest_dir,
            excluded_paths=set(),
            repo_root=tmp_path,
            dry_run=False,
        )
        output = capsys.readouterr().out
        assert output.startswith("FAIL: ")
        assert f"  Destination: {dest_dir}/settings.toml" in output
    finally:
        dest_dir.chmod(0o700)

    assert read_filesystem(tmp_path) == initial_state


def test_rejects_src_file_when_dest_is_a_directory(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings": File(),
        "destination": Directory(),
        "destination/settings": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_dest_symlink_even_if_it_points_to_the_src_directory(
    tmp_path: Path,
) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/config-dir": Directory(),
        "source/config-dir/editor.toml": File(),
        "destination": Directory(),
        "destination/config-dir": Symlink("../source/config-dir"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_src_directory_when_dest_is_a_file(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings": Directory(),
        "source/settings/editor.toml": File(),
        "destination": Directory(),
        "destination/settings": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_dest_symlink_to_a_different_file(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/settings.toml": File(),
        "destination": Directory(),
        "destination/settings.toml": Symlink("missing.toml"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_duplicate_src_files(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "first": Directory(),
        "first/settings.toml": File(),
        "second": Directory(),
        "second/settings.toml": File(),
        "destination": Directory(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "first", tmp_path / "second"),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_rejects_target_overlapping_src_dir(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/source": Directory(),
        "source/source/settings.toml": File(),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path,
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state


def test_conflict_prevents_otherwise_valid_changes(tmp_path: Path) -> None:
    initial_state: FileSystemState = {
        "source": Directory(),
        "source/a-new.txt": File(),
        "source/z-conflict.txt": File(),
        "destination": Directory(),
        "destination/z-conflict.txt": File("keep me"),
    }
    create_filesystem(tmp_path, initial_state)

    result = install(
        src_dirs=(tmp_path / "source",),
        dest_dir=tmp_path / "destination",
        excluded_paths=set(),
        repo_root=tmp_path,
        dry_run=False,
    )

    assert not result
    assert read_filesystem(tmp_path) == initial_state
