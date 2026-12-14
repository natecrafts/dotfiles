#!/usr/bin/env python3
"""Install directories of dotfiles with relative symlinks.

See docs/design/dotfiles.md for the desired filesystem state and validation rules.
"""

import argparse
import errno
import os
import stat
import tomllib
from collections.abc import Sequence, Set
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


def find_source_error(path: Path) -> str | None:
    try:
        mode = path.stat().st_mode
    except OSError as error:
        if error.errno in (errno.ENOENT, errno.ENOTDIR):
            return "Source path or symlink target is missing."
        if error.errno == errno.ELOOP:
            return "Source symlink has a circular reference or too many links."
        return f"Cannot access source: {error}"
    if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
        return "Unsupported source type: expected a regular file or directory."
    return None


def load_ignore_config(
    toml_text: str, *, source_name: str = "ignore config"
) -> frozenset[str]:
    try:
        config = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"{source_name}: {error}") from error

    unknown = config.keys() - {"ignore"}
    if unknown:
        raise ValueError(
            f"{source_name}: unknown top-level keys: {', '.join(sorted(unknown))}"
        )

    ignore_section = config.get("ignore", {})
    if not isinstance(ignore_section, dict):
        raise ValueError(f"{source_name}: ignore must be a table")
    unknown = ignore_section.keys() - {"excluded_paths"}
    if unknown:
        raise ValueError(
            f"{source_name}: unknown ignore keys: {', '.join(sorted(unknown))}"
        )

    raw_paths = ignore_section.get("excluded_paths", [])
    if not isinstance(raw_paths, list):
        raise ValueError(
            f"{source_name}: ignore.excluded_paths must be a TOML array, "
            f"got {type(raw_paths).__name__}"
        )
    excluded_paths = []
    for index, path in enumerate(raw_paths):
        if not isinstance(path, str):
            raise ValueError(
                f"{source_name}: ignore.excluded_paths[{index}] must be a string, "
                f"got {type(path).__name__}"
            )
        parts = path.split("/")
        if any(part in ("", ".", "..") for part in parts):
            raise ValueError(
                f"{source_name}: ignore.excluded_paths[{index}] must be a "
                f"relative path, got {path!r}"
            )
        excluded_paths.append(path)
    return frozenset(excluded_paths)


@dataclass
class InstallStep:
    kind: Literal["ensure_dir", "ensure_symlink", "fail", "blocked"]
    source: Path
    target: Path
    reason: str | None = None


def find_containing_src_dir(path: Path, src_dirs: Sequence[Path]) -> Path | None:
    for src_dir in src_dirs:
        if path.is_relative_to(src_dir):
            return src_dir
    return None


def is_correct_symlink(target: Path, source: Path) -> bool:
    if not target.is_symlink():
        return False

    # This repository is the sole authority for the symlinks it manages.
    # Accept only the exact relative link this installer would create.
    relative = os.path.relpath(source, start=target.parent)
    return os.readlink(target) == relative


def find_destination_error(target: Path, *, link_source: Path | None) -> str | None:
    """Check for a real directory when no link source is required."""
    try:
        mode = target.lstat().st_mode
    except FileNotFoundError:
        return None
    except OSError as error:
        return f"Cannot inspect destination: {error}"

    if link_source is None:
        if stat.S_ISLNK(mode):
            return "Cannot ensure directory: destination is a symlink."
        if not stat.S_ISDIR(mode):
            return "Cannot create directory: destination is a file."
    elif stat.S_ISLNK(mode):
        try:
            if not is_correct_symlink(target, link_source):
                return "Destination already exists as a different symlink."
        except OSError as error:
            return f"Cannot inspect destination: {error}"
    elif stat.S_ISDIR(mode):
        return "Cannot create symlink: destination is a directory."
    else:
        return "Destination already exists."
    return None


def find_source_exclusion(
    src_dir: Path, repo_root: Path, excluded_paths: Set[str]
) -> str | None:
    if not src_dir.is_relative_to(repo_root):
        return None
    relative = src_dir.relative_to(repo_root)
    for path in (relative, *relative.parents):
        if path.as_posix() in excluded_paths:
            return path.as_posix()
    return None


def plan_install(
    src_dirs: Sequence[Path],
    dest_dir: Path,
    excluded_paths: Set[str],
    repo_root: Path,
) -> list[InstallStep]:
    steps: list[InstallStep] = []
    children: dict[Path, list[Path]] = {}

    def collect_sources(src_dir: Path, current_dest_dir: Path) -> None:
        try:
            entries = sorted(src_dir.iterdir())
        except OSError as error:
            steps.append(
                InstallStep(
                    kind="fail",
                    source=src_dir,
                    target=current_dest_dir,
                    reason=f"Cannot list source directory: {error}",
                )
            )
            return

        children[src_dir] = []
        for entry in entries:
            if entry.is_relative_to(repo_root):
                relative_path = entry.relative_to(repo_root).as_posix()
                if relative_path in excluded_paths:
                    continue
            target = current_dest_dir / entry.name
            reason = find_source_error(entry)
            if reason is not None:
                steps.append(
                    InstallStep(kind="fail", source=entry, target=target, reason=reason)
                )
                continue
            if not entry.is_symlink() and entry.is_dir():
                collect_sources(entry, target)
                if entry not in children:
                    continue
            children[src_dir].append(entry)

    def record_descendants_as_not_run(source: Path, target: Path) -> None:
        # Every source entry still needs a status line. Use the collected entries
        # so we never inspect destination paths below an incompatible entry.
        for entry in children.get(source, []):
            dest_path = target / entry.name
            steps.append(InstallStep(kind="blocked", source=entry, target=dest_path))
            record_descendants_as_not_run(entry, dest_path)

    def visit(current_src_dirs: Sequence[Path], current_dest_dir: Path) -> None:
        entries_by_name: dict[str, list[Path]] = {}
        for src_dir in current_src_dirs:
            for entry in children.get(src_dir, []):
                entries_by_name.setdefault(entry.name, []).append(entry)

        for name, entries in sorted(entries_by_name.items()):
            target = current_dest_dir / name
            reason: str | None
            containing_src_dir = find_containing_src_dir(target, src_dirs)
            if containing_src_dir is not None:
                reason = f"Target overlaps source directory {containing_src_dir}."
            elif all(entry in children for entry in entries):
                reason = find_destination_error(target, link_source=None)
                if reason is None:
                    for entry in entries:
                        steps.append(
                            InstallStep(kind="ensure_dir", source=entry, target=target)
                        )
                    visit(current_src_dirs=entries, current_dest_dir=target)
                    continue
            elif len(entries) > 1:
                reason = "Multiple sources claim this path."
            else:
                (source,) = entries
                reason = find_destination_error(target, link_source=source)
                if reason is None:
                    steps.append(
                        InstallStep(kind="ensure_symlink", source=source, target=target)
                    )
                    continue

            for entry in entries:
                steps.append(
                    InstallStep(kind="fail", source=entry, target=target, reason=reason)
                )
                record_descendants_as_not_run(entry, target)

    # Validate all source roots before scanning any of their contents.
    for src_dir in src_dirs:
        exclusion = find_source_exclusion(src_dir, repo_root, excluded_paths)
        if exclusion is not None:
            steps.append(
                InstallStep(
                    kind="fail",
                    source=src_dir,
                    target=dest_dir,
                    reason=f"Excluded by ignore.excluded_paths: {exclusion!r}.",
                )
            )
    if steps:
        return steps

    for src_dir in src_dirs:
        collect_sources(src_dir, dest_dir)
    visit(src_dirs, dest_dir)
    return steps


def print_install_status(
    source: str, target: str, status: str, reason: str | None = None
) -> None:
    message = f"{source} -> {target} ... {status}"
    if reason is not None:
        message += f"\n  {reason}"
    print(message, flush=True)


def run_install(steps: Sequence[InstallStep], *, dry_run: bool) -> bool:
    failed = any(step.kind == "fail" for step in steps)
    for step in steps:
        reason = step.reason
        if step.kind == "fail":
            status = "FAIL"
        elif failed or step.kind == "blocked":
            status = "NOT_RUN"
        else:
            try:
                if step.kind == "ensure_dir":
                    if step.target.is_symlink():
                        raise FileExistsError(
                            "Cannot ensure directory: destination is a symlink."
                        )
                    if not dry_run:
                        step.target.mkdir(exist_ok=True)
                    status = "WOULD_ENSURE" if dry_run else "SUCCESS"
                elif is_correct_symlink(step.target, step.source):
                    status = "ALREADY_LINKED"
                elif dry_run:
                    status = "WOULD_CREATE"
                else:
                    link = os.path.relpath(step.source, start=step.target.parent)
                    step.target.symlink_to(link)
                    status = "SUCCESS"
            except OSError as error:
                status = "FAIL"
                reason = str(error)
                failed = True
        print_install_status(
            source=str(step.source),
            target=str(step.target),
            status=status,
            reason=reason,
        )

    if not steps and not dry_run:
        print("Nothing to install; no changes needed.")
    return not failed


def install(
    src_dirs: Sequence[Path],
    dest_dir: Path,
    excluded_paths: Set[str],
    repo_root: Path,
    *,
    dry_run: bool,
) -> bool:
    """Return whether installation or dry-run validation succeeded."""
    steps = plan_install(src_dirs, dest_dir, excluded_paths, repo_root)
    return run_install(steps, dry_run=dry_run)


def validate_directory(raw_path: str, *, role: str) -> Path:
    if raw_path == "":
        raise ValueError(
            f"{role} path must not be empty. Use '.' for the current directory."
        )
    path = Path(raw_path).expanduser().absolute()
    current = Path(path.anchor)
    # Resolving first would hide symlinks, including those followed by "..".
    for part in path.parts[1:]:
        if part == "..":
            current = current.parent
            continue
        current = current / part
        try:
            mode = current.lstat().st_mode
        except FileNotFoundError as error:
            raise ValueError(
                f"{role} path is not a directory: {current} (missing)"
            ) from error
        if stat.S_ISLNK(mode):
            raise ValueError(f"{role} path {raw_path}: {current} is a symlink.")
        if not stat.S_ISDIR(mode):
            raise ValueError(f"{role} path is not a directory: {current}")
    # Compare canonical paths so equivalent spellings cannot hide an overlap.
    # Fail if the directory can no longer be resolved after validation.
    return current.resolve(strict=True)


def validate_directories(
    raw_sources: Sequence[str], raw_destination: str
) -> tuple[list[Path], Path]:
    sources: dict[Path, str] = {}
    errors = []
    for raw_source in raw_sources:
        try:
            source = validate_directory(raw_source, role="Source")
        except (OSError, RuntimeError, ValueError) as error:
            errors.append(str(error))
            continue
        for other, raw_other in sources.items():
            if source == other:
                errors.append(
                    f"Duplicate source directories: {raw_other} and {raw_source}."
                )
            elif source.is_relative_to(other) or other.is_relative_to(source):
                errors.append(
                    f"Nested source directories: {raw_other} and {raw_source}."
                )
        sources.setdefault(source, raw_source)

    try:
        destination = validate_directory(raw_destination, role="Destination")
    except (OSError, RuntimeError, ValueError) as error:
        errors.append(str(error))
        raise ValueError("\n  ".join(errors)) from error

    for source in sources:
        if destination.is_relative_to(source):
            errors.append(
                f"Destination directory {destination} must be outside "
                f"source directory {source}."
            )
    if errors:
        raise ValueError("\n  ".join(errors))
    return list(sources), destination


def main(args: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0] if __doc__ else None
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    install_parser = subcommands.add_parser(
        "install", help="symlink the contents of source directories"
    )
    install_parser.add_argument(
        "src_dirs", nargs="+", metavar="source", help="source directories"
    )
    install_parser.add_argument(
        "--dest-dir",
        default="~",
        help="existing destination directory (default: $HOME)",
    )
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what install would do without making changes",
    )
    try:
        parsed_args = parser.parse_args(args)
    except SystemExit as error:
        if isinstance(error.code, int):
            return error.code
        return 1

    try:
        src_dirs, dest_dir = validate_directories(
            parsed_args.src_dirs, parsed_args.dest_dir
        )

        config_path = Path(__file__).resolve().with_name("dotfiles.toml")
        excluded_paths = load_ignore_config(
            toml_text=config_path.read_text(encoding="utf-8"),
            source_name=str(config_path),
        )
        success = install(
            src_dirs=src_dirs,
            dest_dir=dest_dir,
            excluded_paths=excluded_paths,
            repo_root=config_path.parent,
            dry_run=parsed_args.dry_run,
        )
        return 0 if success else 1
    except (OSError, RuntimeError, ValueError) as error:
        print_install_status(
            source=", ".join(parsed_args.src_dirs),
            target=parsed_args.dest_dir,
            status="FAIL",
            reason=str(error),
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
