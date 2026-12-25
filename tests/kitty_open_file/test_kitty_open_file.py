import socket
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from kitty_open_file import find_token, resolve_file, select_editor


def test_click_on_line_number_in_diagnostic() -> None:
    assert find_token("error src/main.py:42: broken", 19, len) == "src/main.py:42"


def test_click_between_paths() -> None:
    assert find_token("one.py two.py", 6, len) is None


def test_relative_location_uses_terminal_directory(tmp_path: Path) -> None:
    source = tmp_path / "src"
    source.mkdir()
    script = source / "main.py"
    script.touch()
    assert resolve_file("src/main.py:42:7", tmp_path) == f"{script}:42:7"


def test_absolute_filename_with_colon_takes_precedence(tmp_path: Path) -> None:
    script = tmp_path / "main.py:42"
    script.touch()
    assert resolve_file(str(script), tmp_path) == str(script)


def test_file_url_decodes_spaces(tmp_path: Path) -> None:
    script = tmp_path / "some file.py"
    script.touch()
    assert resolve_file(script.as_uri(), tmp_path) == str(script)


def test_foreign_host_does_not_open_local_file(tmp_path: Path) -> None:
    script = tmp_path / "main.py"
    script.touch()
    assert resolve_file(f"file://remote.example{script}", tmp_path) is None


def test_missing_file_and_directory_are_ignored(tmp_path: Path) -> None:
    assert resolve_file("missing.py:42", tmp_path) is None
    assert resolve_file(".", tmp_path) is None


def test_select_most_recent_editor_with_a_socket() -> None:
    # Keep paths below the macOS Unix socket length limit.
    with TemporaryDirectory(dir="/tmp") as directory:
        first = f"{directory}/first.sock"
        second = f"{directory}/second.sock"
        with socket.socket(socket.AF_UNIX) as a, socket.socket(socket.AF_UNIX) as b:
            a.bind(first)
            a.listen()
            b.bind(second)
            b.listen()
            windows = [
                SimpleNamespace(last_focused_at=2, user_vars={"nvim_socket": second}),
                SimpleNamespace(last_focused_at=1, user_vars={"nvim_socket": first}),
                SimpleNamespace(last_focused_at=3, user_vars={}),
            ]
            assert select_editor(windows) is windows[0]
            b.close()
            assert select_editor(windows) is windows[1]


def test_missing_socket_leaves_no_editor(tmp_path: Path) -> None:
    variables = {"nvim_socket": str(tmp_path / "missing.sock")}
    window = SimpleNamespace(last_focused_at=1, user_vars=variables)
    assert select_editor([window]) is None
