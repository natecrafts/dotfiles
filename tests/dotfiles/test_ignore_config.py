import tomllib
from pathlib import Path

import pytest

from dotfiles import load_ignore_config


def test_loads_literal_exclusions_from_text() -> None:
    excluded_paths = load_ignore_config(
        """
        [ignore]
        excluded_paths = [
            "README.md",
            "notes[1].txt",
            ".config/nvim/cache",
            "README.md",
        ]
        """
    )

    assert excluded_paths == frozenset(
        {
            "README.md",
            "notes[1].txt",
            ".config/nvim/cache",
        }
    )


def test_loads_file_contents(tmp_path: Path) -> None:
    config_file = tmp_path / "dotfiles.toml"
    config_file.write_text('[ignore]\nexcluded_paths = ["cache"]\n', encoding="utf-8")

    excluded_paths = load_ignore_config(
        toml_text=config_file.read_text(encoding="utf-8"),
        source_name=str(config_file),
    )

    assert excluded_paths == frozenset({"cache"})


@pytest.mark.parametrize(
    "toml_text",
    [
        "",
        "[ignore]",
        "[ignore]\nexcluded_paths = []",
    ],
)
def test_missing_or_empty_excluded_paths_means_no_exclusions(toml_text: str) -> None:
    assert load_ignore_config(toml_text) == frozenset()


@pytest.mark.parametrize(
    ("toml_text", "reason"),
    [
        (
            '[ignroe]\nexcluded_paths = ["home/private"]',
            "unknown top-level keys: ignroe",
        ),
        ('excluded_paths = ["home/private"]', "unknown top-level keys: excluded_paths"),
        ('ignore = "cache"', "ignore must be a table"),
        ("[ignore]\nunknown = []", "unknown ignore keys: unknown"),
        (
            '[ignore]\nexcluded_paths = "README.md"',
            "ignore.excluded_paths must be a TOML array, got str",
        ),
        (
            '[ignore]\nexcluded_paths = ["cache", 42]',
            "ignore.excluded_paths[1] must be a string, got int",
        ),
        (
            '[ignore]\nexcluded_paths = ["/cache"]',
            "ignore.excluded_paths[0] must be a relative path, got '/cache'",
        ),
        (
            '[ignore]\nexcluded_paths = ["../README.md"]',
            "ignore.excluded_paths[0] must be a relative path, got '../README.md'",
        ),
    ],
)
def test_reports_invalid_config_with_source_name(toml_text: str, reason: str) -> None:
    with pytest.raises(ValueError) as error:
        load_ignore_config(toml_text=toml_text, source_name="test.toml")

    assert str(error.value) == f"test.toml: {reason}"


def test_reports_invalid_toml_with_source_name() -> None:
    with pytest.raises(ValueError, match=r"^test\.toml: ") as error:
        load_ignore_config(toml_text="[ignore", source_name="test.toml")

    assert isinstance(error.value.__cause__, tomllib.TOMLDecodeError)
