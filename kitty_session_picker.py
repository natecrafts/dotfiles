"""Switch to an open Kitty session from a temporary tab."""

# Create the symlink from the repository root:
# ln -s ../../../kitty_session_picker.py home/.config/kitty/kitty_session_picker.py

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if sys.version_info < (3, 11):  # noqa: UP036
    sys.exit("Python 3.11 or newer is required.")
else:
    from kittens.tui.handler import result_handler
    from kitty.constants import kitty_exe
    from kitty.fast_data_types import get_options
    from kitty.session import most_recent_session, switch_to_session

if TYPE_CHECKING:
    from kitty.boss import Boss
    from kitty.window import Window


def main(_args: list[str]) -> int:
    # Kitty loads this entry point but skips it for a no-UI kitten.
    return 0


@result_handler(no_ui=True)
def handle_result(
    _args: list[str], _answer: object, target_window_id: int, boss: Boss
) -> None:
    origin = boss.window_id_map.get(target_window_id)
    if origin is None:
        return

    sessions = sorted(boss.all_loaded_session_names, key=str.casefold)
    if not sessions:
        boss.show_error("Switch session", "No Kitty sessions are open.")
        return

    # Keep the temporary tab visible when the tab bar is filtered by session.
    session = "." if origin.effective_session_name else most_recent_session() or "!"
    response = boss.call_remote_control(
        origin,
        (
            "launch",
            "--type=tab",
            "--tab-title=Switch session",
            f"--add-to-session={session}",
            # The hints overlay needs a window to cover. Don't start a login shell.
            kitty_exe(),
            "+runpy",
            "import signal; signal.pause()",
        ),
    )
    if not isinstance(response, str) or not response.isdecimal():
        boss.show_error("Switch session", "Kitty did not create the picker tab.")
        return
    picker_window = boss.window_id_map.get(int(response))
    if picker_window is None:
        boss.show_error("Switch session", "Kitty did not create the picker tab.")
        return

    chosen_session = None
    picker_window_id = picker_window.id

    def finish(_closed_window: Window) -> None:
        # Switch after removal so Kitty cannot focus the temporary tab itself.
        if chosen_session is not None and switch_to_session(
            boss, chosen_session, only_if_actual_windows_present=True
        ):
            return
        if target_window_id in boss.window_id_map:
            boss.set_active_window(target_window_id, switch_os_window_if_needed=True)

    def close_picker(name: str | None) -> None:
        nonlocal chosen_session
        chosen_session = name
        boss.mark_window_for_close(picker_window_id)

    picker_window.actions_on_removal.append(finish)
    colors = get_options()
    try:
        menu = boss.choose_entry(
            "Select a session to activate",
            ((name, name) for name in sessions),
            close_picker,
            hints_args=(
                f"--hints-foreground-color={colors.background.as_sharp}",
                f"--hints-background-color={colors.foreground.as_sharp}",
            ),
        )
    except Exception:
        boss.mark_window_for_close(picker_window_id)
        raise
    if menu is None:
        boss.mark_window_for_close(picker_window_id)
