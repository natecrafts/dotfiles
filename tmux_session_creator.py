"""Pick a Git project and switch an attached tmux client to its session."""

# Create the symlink from the repository root:
# ln -s ../../../tmux_session_creator.py home/.config/tmux/tmux_session_creator.py

import argparse
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

if sys.version_info < (3, 11):  # noqa: UP036
    sys.exit("Python 3.11 or newer is required.")


def pick_project(picker: Path) -> tuple[Path, str] | None:
    result = subprocess.run(
        [sys.executable, str(picker)], stdout=subprocess.PIPE, encoding="utf-8"
    )
    if result.returncode != 0:
        raise ValueError(f"{picker} exited with status {result.returncode}")
    if not result.stdout.strip():
        return None

    selected = json.loads(result.stdout)
    if isinstance(selected, dict):
        path = selected.get("path")
        label = selected.get("label")
        if isinstance(path, str) and isinstance(label, str) and label:
            project = Path(path)
            if not project.is_absolute() or not project.is_dir():
                raise ValueError(f"Project path is not an absolute directory: {path!r}")
            return project, label
    raise ValueError(f"{picker} did not return a project path and label")


def run_tmux(*args: str) -> subprocess.CompletedProcess[str]:
    # tmux treats a trailing semicolon as a command separator even in argv.
    escaped = [
        arg.removesuffix(";") + r"\;" if arg.endswith(";") else arg for arg in args
    ]
    return subprocess.run(
        ["tmux", *escaped], capture_output=True, text=True, errors="surrogateescape"
    )


def require_success(result: subprocess.CompletedProcess[str], action: str) -> None:
    if result.returncode != 0:
        detail = result.stderr.strip() or f"tmux exited with status {result.returncode}"
        raise ValueError(f"{action}: {detail}")


def open_project(project: Path, label: str, *, client: str) -> None:
    # Preserve the old sessioniser's names, including tmux's substitution for ':'.
    name = (project.name or "root") if label == "." else label
    name = name.replace(".", "_").replace(":", "_")
    target = f"={name}"
    exists = run_tmux("has-session", "-t", target)
    if exists.returncode != 0:
        # new-session expands tmux formats in -c; pass the directory literally.
        start_directory_arg = str(project).replace("#", "##")
        created = run_tmux("new-session", "-d", "-s", name, "-c", start_directory_arg)
        require_success(created, f"Cannot create session {name!r}")
    else:
        current = run_tmux(
            "display-message", "-p", "-t", f"{target}:", "#{session_path}"
        )
        require_success(current, f"Cannot check directory of session {name!r}")
        session_directory = Path(current.stdout.removesuffix("\n"))
        if session_directory.resolve() != project.resolve():
            raise ValueError(
                f"Session {name!r} is rooted at {str(session_directory)!r}, "
                f"not {str(project)!r}"
            )

    switched = run_tmux("switch-client", "-c", client, "-t", target)
    require_success(switched, f"Cannot switch client {client!r} to session {name!r}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--client", required=True, help="Attached tmux client to switch"
    )
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 1

    try:
        selected = pick_project(Path.home() / ".local/bin/project_picker.py")
        if selected is None:
            return 0
        project, label = selected
        open_project(project, label, client=args.client)
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        print(f"tmux_session_creator: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
