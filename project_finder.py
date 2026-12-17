"""List Git projects as a JSON array of paths and labels."""

# Create the symlink from the repository root:
# ln -s ../../../project_finder.py home/.local/bin/project_finder.py

import argparse
import json
import os
import sys
from collections.abc import Sequence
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
    except (OSError, RuntimeError) as error:
        print(f"project_finder: {error}", file=sys.stderr)
        return 1

    projects = [
        {"path": str(root_path / label), "label": label} for label in repositories
    ]
    print(json.dumps(projects))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
