"""Verify manually managed settings in existing JSON and TOML files."""

import argparse
import json
import sys
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

MANUAL_CONFIG_FILES = [
    ".codex/config.toml",
    ".gemini/antigravity-cli/settings.json",
]


@dataclass(frozen=True)
class Issue:
    path: tuple[str, ...]
    expected: object
    actual: object = None
    missing: bool = False

    def format_message(self, target: Path) -> str:
        field = ".".join(self.path) if self.path else "<root>"
        location = f"  Target: {target}\n  Field: {field}"
        if self.missing:
            return f"Missing field.\n{location}"
        return (
            f"Different value.\n{location}\n"
            f"  Expected: {self.expected!r}\n  Actual: {self.actual!r}"
        )


def are_equal(expected: object, actual: object) -> bool:
    # Python considers True and 1 equal, even inside lists and dictionaries.
    if type(expected) is not type(actual):
        return False
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            are_equal(left, right) for left, right in zip(expected, actual)
        )
    if isinstance(expected, dict) and isinstance(actual, dict):
        return expected.keys() == actual.keys() and all(
            are_equal(value, actual[key]) for key, value in expected.items()
        )
    return expected == actual


def verify(input_data: object, output_data: object) -> list[Issue]:
    """Require source fields recursively, comparing lists as whole values."""
    issues: list[Issue] = []

    def compare(expected: object, actual: object, path: tuple[str, ...]) -> None:
        if isinstance(expected, dict) and isinstance(actual, dict):
            for key, value in expected.items():
                field_path = (*path, key)
                if key not in actual:
                    issues.append(Issue(field_path, value, missing=True))
                # "<any>" requires the field but accepts every value, including null.
                elif value != "<any>":
                    compare(value, actual[key], field_path)
        elif not are_equal(expected, actual):
            issues.append(Issue(path, expected, actual))

    compare(input_data, output_data, ())
    return issues


def read_config(path: Path) -> object:
    data = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(data)
    if path.suffix == ".toml":
        return tomllib.loads(data)
    raise ValueError(f"Unsupported file extension: {path.suffix}")


def check_file(source: Path, target: Path) -> list[str]:
    errors = []
    try:
        output_data = read_config(target)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        output_data = None
        errors.append(f"Cannot read target.\n  Target: {target}\n  Error: {error}")

    try:
        input_data = read_config(source)
    except (OSError, ValueError) as error:
        errors.append(f"Cannot read source.\n  Source: {source}\n  Error: {error}")
        return errors

    if errors:
        return errors
    return [issue.format_message(target) for issue in verify(input_data, output_data)]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "manual",
        help="Directory containing required settings (default: repository manual/).",
    )
    parser.add_argument(
        "--target-dir",
        type=Path,
        default=Path.home(),
        help="Directory containing files to verify (default: home directory).",
    )
    args = parser.parse_args(argv)

    errors: list[str] = []
    for relative_path in MANUAL_CONFIG_FILES:
        source = args.source_dir / relative_path
        target = args.target_dir / relative_path
        errors.extend(check_file(source, target))

    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
