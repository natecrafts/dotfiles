"""Install directories of dotfiles with relative symlinks."""

# See docs/design/dotfiles.md for the desired filesystem state and validation rules.

import argparse
import errno
import os
import stat
import sys
from collections.abc import Sequence, Set
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from typing import Literal

if sys.version_info < (3, 11):  # noqa: UP036
    sys.exit("Python 3.11 or newer is required.")
else:
    import tomllib


def find_source_error(path: Path) -> str | None:
    try:
        mode = path.stat().st_mode
    except OSError as error:
        if error.errno in (errno.ENOENT, errno.ENOTDIR):
            try:
                target = os.readlink(path)
            except FileNotFoundError:
                return "Source path is missing."
            except OSError as link_error:
                return f"Cannot access source: {link_error}"

            if error.errno == errno.ENOTDIR:
                reason = "The target path uses a file as a directory."
            else:
                reason = "Its target does not exist."
            resolved = os.path.realpath(path.parent / target)
            return (
                f"The source is a symlink. {reason}\n"
                f"  Target: {target}\n"
                f"  Resolved target: {resolved}"
            )
        if error.errno == errno.ELOOP:
            return (
                "Cannot follow the source symlink. The chain is too long or circular."
            )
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


@dataclass(frozen=True)
class DesiredEntry:
    src_path: Path
    dest_path: Path
    kind: Literal["directory", "symlink"]


@dataclass(frozen=True)
class ValidationError:
    src_path: Path
    dest_path: Path
    reason: str


def find_containing_src_dir(path: Path, src_dirs: Sequence[Path]) -> Path | None:
    for src_dir in src_dirs:
        if path.is_relative_to(src_dir):
            return src_dir
    return None


def is_correct_symlink(dest_path: Path, src_path: Path) -> bool:
    if not dest_path.is_symlink():
        return False

    # This repository is the sole authority for the symlinks it manages.
    # Accept only the exact relative link this installer would create.
    relative = os.path.relpath(src_path, start=dest_path.parent)
    return os.readlink(dest_path) == relative


def find_destination_error(entry: DesiredEntry) -> str | None:
    try:
        mode = entry.dest_path.lstat().st_mode
    except FileNotFoundError:
        return None
    except OSError as error:
        return f"Cannot inspect destination: {error}"

    if entry.kind == "directory":
        if stat.S_ISLNK(mode):
            return "The destination must be a directory. It is a symlink."
        if not stat.S_ISDIR(mode):
            return "Cannot create a directory. The destination is a file."
    elif stat.S_ISLNK(mode):
        try:
            if not is_correct_symlink(entry.dest_path, entry.src_path):
                return "The destination is already a symlink with a different target."
        except OSError as error:
            return f"Cannot inspect destination: {error}"
    elif stat.S_ISDIR(mode):
        return "Cannot create a symlink. The destination is a directory."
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


def collect_source_entries(
    src_dirs: Sequence[Path],
    dest_dir: Path,
    excluded_paths: Set[str],
    repo_root: Path,
) -> tuple[list[DesiredEntry], list[ValidationError]]:
    """Describe the desired entries without inspecting the destination."""
    entries: list[DesiredEntry] = []
    errors: list[ValidationError] = []

    # An explicit source argument must not bypass an exclusion.
    for src_dir in src_dirs:
        exclusion = find_source_exclusion(src_dir, repo_root, excluded_paths)
        if exclusion is not None:
            reason = f"Excluded by ignore.excluded_paths: {exclusion!r}."
            errors.append(ValidationError(src_dir, dest_dir, reason))
    if errors:
        return entries, errors

    def collect_directory(src_dir: Path, dest_dir: Path, *, is_root: bool) -> None:
        try:
            children = sorted(src_dir.iterdir())
        except OSError as error:
            message = f"Cannot list source directory: {error}"
            errors.append(ValidationError(src_dir, dest_dir, message))
            return

        if not is_root:
            entries.append(DesiredEntry(src_dir, dest_dir, kind="directory"))

        for src_path in children:
            if src_path.is_relative_to(repo_root):
                relative_path = src_path.relative_to(repo_root).as_posix()
                if relative_path in excluded_paths:
                    continue
            dest_path = dest_dir / src_path.name
            reason = find_source_error(src_path)
            if reason is not None:
                errors.append(ValidationError(src_path, dest_path, reason))
            elif not src_path.is_symlink() and src_path.is_dir():
                collect_directory(src_path, dest_path, is_root=False)
            else:
                entries.append(DesiredEntry(src_path, dest_path, kind="symlink"))

    for src_dir in src_dirs:
        collect_directory(src_dir, dest_dir, is_root=True)
    return entries, errors


def validate_destinations(
    entries: Sequence[DesiredEntry], src_dirs: Sequence[Path]
) -> list[ValidationError]:
    """Check entries sorted by destination, with parents before their children."""
    errors = []
    invalid_paths = set()
    for dest_path, group in groupby(entries, key=lambda entry: entry.dest_path):
        # Never inspect a path through an incompatible parent, such as a symlink.
        if any(parent in invalid_paths for parent in dest_path.parents):
            continue

        claims = list(group)
        containing_src_dir = find_containing_src_dir(dest_path, src_dirs)
        reason: str | None
        if containing_src_dir is not None:
            reason = f"Target overlaps source directory {containing_src_dir}."
        elif len(claims) > 1 and any(entry.kind != "directory" for entry in claims):
            reason = "Multiple sources claim this path."
        else:
            # Only real directories can share a destination, so one check suffices.
            reason = find_destination_error(claims[0])

        if reason is not None:
            invalid_paths.add(dest_path)
            for entry in claims:
                errors.append(ValidationError(entry.src_path, dest_path, reason))
    return errors


def print_install_status(
    src_path: str, dest_path: str, status: str, reason: str | None = None
) -> None:
    if reason is None:
        message = f"{src_path} -> {dest_path} ... {status}"
    else:
        summary, newline, details = reason.partition("\n")
        message = (
            f"{status}: {summary}\n"
            f"  Source: {src_path}{newline}{details}\n"
            f"  Destination: {dest_path}"
        )
    print(message, flush=True)


def report_validation_errors(
    entries: Sequence[DesiredEntry],
    errors: Sequence[ValidationError],
    *,
    verbose: bool = False,
) -> None:
    for error in errors:
        print_install_status(
            src_path=str(error.src_path),
            dest_path=str(error.dest_path),
            status="FAIL",
            reason=error.reason,
        )
    if not verbose:
        return
    failed_src_paths = {error.src_path for error in errors}
    for entry in entries:
        if entry.kind == "symlink" and entry.src_path not in failed_src_paths:
            print_install_status(
                src_path=str(entry.src_path),
                dest_path=str(entry.dest_path),
                status="NOT_RUN",
            )


def ensure_entry(
    entry: DesiredEntry, *, dry_run: bool
) -> Literal["WOULD_CREATE", "ALREADY_LINKED", "SUCCESS"]:
    if entry.kind == "directory":
        if entry.dest_path.is_symlink():
            raise FileExistsError(
                "The destination must be a directory. It is a symlink."
            )
        if not dry_run:
            entry.dest_path.mkdir(exist_ok=True)
        return "SUCCESS"

    if is_correct_symlink(entry.dest_path, entry.src_path):
        return "ALREADY_LINKED"
    if dry_run:
        return "WOULD_CREATE"

    link = os.path.relpath(entry.src_path, start=entry.dest_path.parent)
    entry.dest_path.symlink_to(link)
    return "SUCCESS"


def run_install(
    entries: Sequence[DesiredEntry], *, dry_run: bool, verbose: bool = False
) -> bool:
    failed = False
    for entry in entries:
        reason = None
        if failed:
            status = "NOT_RUN"
        else:
            try:
                status = ensure_entry(entry, dry_run=dry_run)
            except OSError as error:
                status = "FAIL"
                reason = str(error)
                failed = True
        should_print = status == "FAIL" or (
            entry.kind == "symlink"
            and (verbose or status in ("SUCCESS", "WOULD_CREATE"))
        )
        if should_print:
            print_install_status(
                src_path=str(entry.src_path),
                dest_path=str(entry.dest_path),
                status=status,
                reason=reason,
            )
    return not failed


def install(
    src_dirs: Sequence[Path],
    dest_dir: Path,
    excluded_paths: Set[str],
    repo_root: Path,
    *,
    dry_run: bool,
    verbose: bool = False,
) -> bool:
    """Return whether installation or dry-run validation succeeded."""
    entries, errors = collect_source_entries(
        src_dirs, dest_dir, excluded_paths, repo_root
    )
    # Group shared destinations and ensure directories precede their contents.
    entries.sort(key=lambda entry: entry.dest_path)
    errors.extend(validate_destinations(entries, src_dirs))
    if errors:
        report_validation_errors(entries, errors, verbose=verbose)
        return False
    return run_install(entries, dry_run=dry_run, verbose=verbose)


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
    raw_src_dirs: Sequence[str], raw_dest_dir: str
) -> tuple[list[Path], Path]:
    src_dirs: dict[Path, str] = {}
    errors = []
    for raw_src_dir in raw_src_dirs:
        try:
            src_dir = validate_directory(raw_src_dir, role="Source")
        except (OSError, RuntimeError, ValueError) as error:
            errors.append(str(error))
            continue
        for other, raw_other in src_dirs.items():
            if src_dir == other:
                errors.append(
                    f"Duplicate source directories: {raw_other} and {raw_src_dir}."
                )
            elif src_dir.is_relative_to(other) or other.is_relative_to(src_dir):
                errors.append(
                    f"Nested source directories: {raw_other} and {raw_src_dir}."
                )
        src_dirs.setdefault(src_dir, raw_src_dir)

    try:
        dest_dir = validate_directory(raw_dest_dir, role="Destination")
    except (OSError, RuntimeError, ValueError) as error:
        errors.append(str(error))
        raise ValueError("\n  ".join(errors)) from error

    for src_dir in src_dirs:
        if dest_dir.is_relative_to(src_dir):
            errors.append(
                f"Destination directory {dest_dir} must be outside "
                f"source directory {src_dir}."
            )
    if errors:
        raise ValueError("\n  ".join(errors))
    return list(src_dirs), dest_dir


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "src_dirs", nargs="+", metavar="SRC_DIR", help="one or more source directories"
    )
    parser.add_argument(
        "--dest-dir",
        default="~",
        help="existing destination directory (default: $HOME)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what install would do without making changes",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="show unchanged and skipped symlinks in addition to changes and failures",
    )
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        if isinstance(error.code, int):
            return error.code
        return 1

    try:
        src_dirs, dest_dir = validate_directories(args.src_dirs, args.dest_dir)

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
            dry_run=args.dry_run,
            verbose=args.verbose,
        )
        return 0 if success else 1
    except (OSError, RuntimeError, ValueError) as error:
        print(f"FAIL: {error}", flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
