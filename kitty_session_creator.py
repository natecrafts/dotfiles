"""Run the project picker in an overlay and open its selection in Kitty."""

# Create the symlink from the repository root:
# ln -s ../../../kitty_session_creator.py home/.config/kitty/kitty_session_creator.py

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if sys.version_info < (3, 11):  # noqa: UP036
    sys.exit("Python 3.11 or newer is required.")

if TYPE_CHECKING:
    from kitty.boss import Boss


def main(args: list[str]) -> dict[str, str] | None:
    picker_path = args[1] if len(args) > 1 else "~/.local/bin/project_picker.py"
    picker = Path(picker_path).expanduser()
    python = Path.home() / ".local/bin/python3"
    try:
        result = subprocess.run(
            [python, picker, *args[2:]], capture_output=True, encoding="utf-8"
        )
        if result.returncode != 0:
            message = result.stderr.strip()
            if not message:
                message = f"{picker} exited with status {result.returncode}"
            return {"error": message}
        if not result.stdout.strip():
            return None
        selected = json.loads(result.stdout)
        if isinstance(selected, dict):
            path = selected.get("path")
            label = selected.get("label")
            if isinstance(path, str) and isinstance(label, str) and label:
                return {"path": path, "label": label}
        raise ValueError(f"{picker} did not return a project path and label")
    except KeyboardInterrupt:
        return None
    except (OSError, ValueError) as error:
        return {"error": str(error)}


def create_session_file(project: Path, session_dir: Path, *, label: str) -> Path:
    if not project.is_absolute() or not project.is_dir():
        raise ValueError(f"Project path is not an absolute directory: {str(project)!r}")
    project_path = str(project)
    if project_path != project_path.rstrip() or project_path.splitlines() != [
        project_path
    ]:
        raise ValueError(f"Path cannot go on a Kitty session line: {project_path!r}")

    # The picker labels the search root itself as '.'. Use its directory name.
    name = (project.name or "root") if label == "." else label.replace("/", "__")
    session_file = session_dir / f"{name}.kitty-session"
    # Kitty expands variables in session files. Double dollars to keep them literal.
    cwd = project_path.replace("$", "$$")
    contents = f"cd {cwd}\nlaunch\n".encode()
    session_dir.mkdir(parents=True, exist_ok=True)
    try:
        with session_file.open("xb") as file:
            file.write(contents)
    except FileExistsError:
        if session_file.read_bytes() != contents:
            raise ValueError(
                f"Session file {session_file} already exists with different contents; "
                f"cannot use it for {project}"
            ) from None
    return session_file


def handle_result(
    _args: list[str], result: dict[str, str] | None, _target_window_id: int, boss: Boss
) -> None:
    if result is None:
        return
    if "error" in result:
        boss.show_error("Project picker", result["error"])
        return

    session_dir = Path.home() / ".local/share/kitty/project-sessions"
    try:
        session_file = create_session_file(
            Path(result["path"]), session_dir, label=result["label"]
        )
    except (OSError, ValueError) as error:
        boss.show_error("Project picker", str(error))
    else:
        boss.goto_session(str(session_file))
