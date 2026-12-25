"""Open clicked files in the most recently focused Neovim in this kitty tab."""

from __future__ import annotations

import re
import socket
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote, urlsplit

if TYPE_CHECKING:
    from kitty.boss import Boss
    from kitty.window import Window


# Keep these suffixes in sync with parse_location in home/.config/nvim/init.lua.
#   main.lua:10      main.lua(10)      Line
#   main.lua:10:5    main.lua(10:5)    Line and column
#   main.lua:10-20   main.lua(10-20)   Inclusive line range
LOCATION = re.compile(r"(?::\d+(?:[:-]\d+)?|\(\d+(?:[:-]\d+)?\))$")


def find_token(text: str, column: int, width: Callable[[str], int]) -> str | None:
    # Mouse coordinates count terminal cells, including wide prompt characters.
    for match in re.finditer(r"\S+", text):
        if width(text[: match.start()]) > column:
            break
        if column < width(text[: match.end()]):
            token = match.group().strip("[]{}<>\"'\x60,;").rstrip(":.")
            if token.startswith("(") and token.endswith(")"):
                return token[1:-1]
            return token if LOCATION.search(token) else token.strip("()")
    return None


def get_clicked_token(origin: Window) -> str | None:
    from kitty.fast_data_types import wcswidth

    mouse = origin.current_mouse_position()
    if mouse is None:
        return None
    screen = origin.screen
    row = mouse["cell_y"]
    column = mouse["cell_x"]
    while row > 0 and screen.visual_line(row - 1).last_char_has_wrapped_flag():
        row -= 1
        column += screen.columns
    line = screen.visual_line(row)
    text = str(line)
    while row + 1 < screen.lines and line.last_char_has_wrapped_flag():
        row += 1
        line = screen.visual_line(row)
        text += str(line)
    return find_token(text, column, wcswidth)


def resolve_file(token: str, cwd: Path) -> str | None:
    if token.startswith("file://"):
        try:
            url = urlsplit(token)
        except ValueError:
            return None
        if url.netloc not in ("", "localhost", socket.gethostname()):
            return None
        token = unquote(url.path)
        if not token.startswith("/"):
            return None
    if not token or "\0" in token:
        return None

    if token.startswith("~/"):
        token = str(Path.home() / token[2:])
    path = cwd / token
    # Prefer an existing literal filename. Otherwise strip the suffix only
    # for the file check and pass it unchanged to Neovim.
    if path.is_file():
        return str(path)
    location = LOCATION.search(token)
    if location:
        path = cwd / token[: location.start()]
        if path.is_file():
            return str(path) + location.group()
    return None


def select_editor(windows: Iterable[Window]) -> Window | None:
    editors = (window for window in windows if window.user_vars.get("nvim_socket"))
    for window in sorted(editors, key=lambda w: w.last_focused_at, reverse=True):
        address = window.user_vars["nvim_socket"]
        # A killed editor may have missed its VimLeavePre callback.
        if not address.startswith("/") or not Path(address).is_socket():
            continue
        # The socket file can outlive the server. Never block kitty waiting for it.
        with socket.socket(socket.AF_UNIX) as client:
            client.setblocking(False)
            if client.connect_ex(address) == 0:
                return window
    return None


def main(_args: list[str]) -> int:
    return 0


def handle_result(
    args: list[str], _answer: object, target_window_id: int, boss: Boss
) -> None:
    from kitty.fast_data_types import click_mouse_url
    from kitty.utils import which

    origin = boss.window_id_map.get(target_window_id)
    if origin is None:
        return
    tab = origin.tabref()
    if tab is None:
        return

    token: str | None
    if len(args) > 1:
        token = args[1]
    else:
        # Let kitty dispatch hyperlinks, including our file rule in open-actions.conf.
        if click_mouse_url(origin.os_window_id, origin.tab_id, origin.id):
            return
        token = get_clicked_token(origin)
        if not token:
            return

    cwd = origin.cwd_of_child
    if not cwd:
        boss.show_error("Open file", "Cannot determine the working directory.")
        return
    filename = resolve_file(token, Path(cwd))
    if filename is None:
        return
    nvim = which("nvim")
    if not nvim:
        boss.show_error("Open file", "Cannot find nvim on kitty's PATH.")
        return

    editor = select_editor(tab)
    if editor is not None:
        address = editor.user_vars["nvim_socket"]
        boss.run_background_process([nvim, "--server", address, "--remote", filename])
        tab.set_active_window(editor)
        return

    response = boss.call_remote_control(
        origin,
        (
            "launch",
            "--location=vsplit",
            f"--next-to=id:{origin.id}",
            f"--cwd={cwd}",
            "--",
            nvim,
            filename,
        ),
    )
    if not isinstance(response, str) or not response.isdecimal():
        boss.show_error("Open file", "Could not create a Neovim pane.")
        return
    # The splits layout inserts a vertical split on the right.
    editor = boss.window_id_map[int(response)]
    tab.swap_windows(editor, origin)
    tab.set_active_window(editor)


if __name__ == "kitten":
    from kittens.tui.handler import result_handler

    handle_result = result_handler(no_ui=True)(handle_result)
