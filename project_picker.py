"""Pick a Git project with fzf and print its path and label as JSON."""

# Create the symlink from the repository root:
# ln -s ../../../project_picker.py home/.local/bin/project_picker.py

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

if sys.version_info < (3, 11):  # noqa: UP036
    sys.exit("Python 3.11 or newer is required.")

MAX_REPO_DEPTH = 4


def get_repositories(root_path: Path) -> list[str]:
    repositories = []
    for dir_path, dir_names, file_names in os.walk(root_path):
        relative_path = Path(dir_path).relative_to(root_path)
        if ".git" in dir_names or ".git" in file_names:
            repositories.append(str(relative_path))
        if len(relative_path.parts) >= MAX_REPO_DEPTH:
            dir_names.clear()
        elif ".git" in dir_names:
            dir_names.remove(".git")
    return sorted(repositories)


def run_fzf(rows: bytes) -> subprocess.CompletedProcess[bytes]:
    fzf = shutil.which("fzf")
    if fzf is None:
        path = os.environ.get("PATH", "<unset>")
        raise RuntimeError(f"fzf not found in PATH: PATH={path!r}")

    return subprocess.run(
        [
            fzf,
            "--read0",
            "--print0",
            "--no-height",
            "--no-multi",
            "--tac",
            "--prompt=Project> ",
        ],
        input=rows,
        stdout=subprocess.PIPE,
    )


def pick_repository(
    repositories: Sequence[str],
    *,
    run_picker: Callable[[bytes], subprocess.CompletedProcess[bytes]] = run_fzf,
) -> str | None:
    rows = b"\0".join(map(os.fsencode, repositories)) + b"\0"
    result = run_picker(rows)
    # Ctrl+C sends an interrupt (SIGINT, number 2). If fzf handles it and exits,
    # it returns 130 (128 + 2). If the interrupt kills fzf directly, Python
    # reports -2 instead. Both mean the user canceled the picker.
    if result.returncode in (1, 128 + signal.SIGINT, -signal.SIGINT):
        return None
    if result.returncode != 0:
        raise RuntimeError(f"fzf exited with status {result.returncode}")

    label = os.fsdecode(result.stdout.removesuffix(b"\0"))
    if label not in repositories:
        raise RuntimeError(f"fzf returned a repository not in the list: {label!r}")
    return label


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        dest="root_path",
        metavar="ROOT",
        default="~/dev",
        help="Search root (default: ~/dev)",
    )
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 1

    try:
        root_path = Path(args.root_path).expanduser().resolve()
        if not root_path.is_dir():
            raise RuntimeError(f"--root {root_path} is not a directory")
        repositories = get_repositories(root_path)
        if not repositories:
            raise RuntimeError(f"No Git repositories found under {root_path}")
        label = pick_repository(repositories)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError) as error:
        print(f"project_picker: {error}", file=sys.stderr)
        return 1

    if label is not None:
        path = str(root_path / label)
        print(
            json.dumps(
                {
                    "path": path,
                    "label": label,
                }
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
