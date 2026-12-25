"""Check relative symlinks within the dotfiles repository."""

import argparse
import os
import stat
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

# Each file or directory maps to its link locations relative to the repo root.
SYMLINKS = {
    "kitty_open_file.py": ["home/.config/kitty/kitty_open_file.py"],
    "kitty_session_creator.py": ["home/.config/kitty/kitty_session_creator.py"],
    "kitty_session_picker.py": ["home/.config/kitty/kitty_session_picker.py"],
    "stylua.toml": ["home/.config/stylua/stylua.toml"],
    "tmux_session_creator.py": ["home/.config/tmux/tmux_session_creator.py"],
    "project_finder.py": ["home/.local/bin/project_finder.py"],
    "project_picker.py": ["home/.local/bin/project_picker.py"],
    "agents/skills/socratic-tutor": [
        # Codex: https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills
        # AGY: https://antigravity.google/docs/skills/#skills-by-surface
        # Link the whole skill directory so its resources travel with SKILL.md.
        "home/.agents/skills/socratic-tutor",
    ],
}


def is_valid_repo_relative_path(path: Path) -> bool:
    """Check that the path is relative, has at least one part, and contains no '..'.

    collect_entries() uses this to validate source and destination paths in
    SYMLINKS. This check does not access the filesystem.
    """
    return bool(path.parts) and not path.is_absolute() and ".." not in path.parts


@dataclass(frozen=True)
class Symlink:
    source: str
    destination: str

    @property
    def target(self) -> str:
        return os.path.relpath(self.source, start=Path(self.destination).parent)

    def format_paths(self) -> str:
        return f"  Source: {self.source}\n  Destination: {self.destination}"


def collect_entries(
    root: Path, links: Mapping[str, Sequence[str]]
) -> tuple[dict[Path, Symlink], set[Path], list[str]]:
    errors: list[str] = []
    symlinks: dict[Path, Symlink] = {}
    directories: set[Path] = set()
    for source, destinations in links.items():
        src = Path(source)
        if not is_valid_repo_relative_path(src):
            errors.append(f"Expected a repository-relative source: {source!r}")
            continue
        try:
            mode = (root / src).stat().st_mode
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                errors.append(f"Expected a regular file or directory: {src}")
        except OSError as error:
            errors.append(f"Cannot access source: {error}")

        for destination in destinations:
            dest = Path(destination)
            if not is_valid_repo_relative_path(dest):
                errors.append(f"Expected a repository-relative link: {destination!r}")
                continue
            if dest in symlinks:
                errors.append(f"Duplicate link location: {dest}")
            symlinks[dest] = Symlink(source, destination)
            directories.update(dest.parents)

    directories.discard(Path("."))
    for conflict in sorted(directories.intersection(symlinks)):
        errors.append(f"Path required as both a directory and a link: {conflict}")

    return symlinks, directories, errors


def check_symlinks(
    root: Path, links: Mapping[str, Sequence[str]], *, create: bool
) -> bool:
    symlinks, directories, errors = collect_entries(root, links)
    # Check parents first so validation never descends through a directory link.
    blocked: set[Path] = set()
    missing_dirs = []
    missing_links = []
    for path in sorted(directories.union(symlinks)):
        if path.parent in blocked:
            blocked.add(path)
            continue
        entry = root / path
        try:
            mode = entry.lstat().st_mode
        except FileNotFoundError:
            if path in directories:
                missing_dirs.append(entry)
            elif create:
                missing_links.append(path)
            else:
                errors.append(f"Missing symlink.\n{symlinks[path].format_paths()}")
            continue
        except OSError as error:
            errors.append(f"Cannot inspect path: {error}")
            blocked.add(path)
            continue

        if path in directories:
            if not stat.S_ISDIR(mode):
                errors.append(f"Expected a real directory: {path}")
                blocked.add(path)
        elif not stat.S_ISLNK(mode):
            errors.append(f"Expected a symlink: {path}")
        else:
            try:
                actual = os.readlink(entry)
            except OSError as error:
                errors.append(f"Cannot read symlink: {error}")
                continue
            if actual != symlinks[path].target:
                errors.append(
                    f"Incorrect symlink.\n{symlinks[path].format_paths()}\n"
                    f"  Actual target: {actual}"
                )

    if errors:
        for message in errors:
            print(message, file=sys.stderr)
        return False

    if not create:
        return True

    try:
        for directory in missing_dirs:
            directory.mkdir()
        for path in missing_links:
            (root / path).symlink_to(symlinks[path].target)
            print(f"Created symlink.\n{symlinks[path].format_paths()}")
    except OSError as error:
        print(f"Cannot create entry: {error}", file=sys.stderr)
        return False
    return True


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--create", action="store_true", help="Create missing directories and links."
    )
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parent
    return 0 if check_symlinks(root, SYMLINKS, create=args.create) else 1


if __name__ == "__main__":
    raise SystemExit(main())
