from pathlib import Path

import pytest

from verify_manual_configs import main

CODEX = Path(".codex/config.toml")
AGY = Path(".gemini/antigravity-cli/settings.json")


def write_config(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")


def run_check(root: Path) -> int:
    return main(
        ["--source-dir", str(root / "source"), "--target-dir", str(root / "home")]
    )


def test_matching_files_are_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    files = {
        tmp_path / "source" / CODEX: '[tui]\nnotifications = true\ntheme = "<any>"',
        tmp_path / "home" / CODEX: '[tui]\nnotifications = true\ntheme = "dark"',
        tmp_path / "source" / AGY: '{"editorMode": "vim", "lightColorScheme": "<any>"}',
        tmp_path / "home" / AGY: '{"editorMode": "vim", "lightColorScheme": null}',
    }
    for path, data in files.items():
        write_config(path, data)

    assert run_check(tmp_path) == 0
    assert capsys.readouterr() == ("", "")
    for path, data in files.items():
        assert path.read_text(encoding="utf-8") == data


def test_missing_targets_are_skipped_without_creating_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_config(tmp_path / "source" / CODEX, "[tui]\nnotifications = true")
    assert run_check(tmp_path) == 0
    assert capsys.readouterr() == ("", "")
    assert not (tmp_path / "home").exists()


def test_reports_all_issues_across_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    codex = tmp_path / "home" / CODEX
    agy = tmp_path / "home" / AGY
    write_config(
        tmp_path / "source" / CODEX, '[tui]\nmode = "vim"\nnotifications = true'
    )
    write_config(codex, '[tui]\nmode = "normal"')
    write_config(tmp_path / "source" / AGY, '{"notifications": true}')
    write_config(agy, '{"notifications": null}')

    assert run_check(tmp_path) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"Different value.\n  Target: {codex}\n  Field: tui.mode\n"
        "  Expected: 'vim'\n  Actual: 'normal'\n"
        f"Missing field.\n  Target: {codex}\n  Field: tui.notifications\n"
        f"Different value.\n  Target: {agy}\n  Field: notifications\n"
        "  Expected: True\n  Actual: None\n"
    )
    assert codex.read_text(encoding="utf-8") == '[tui]\nmode = "normal"'
    assert agy.read_text(encoding="utf-8") == '{"notifications": null}'


def test_reports_invalid_toml_and_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_config(tmp_path / "source" / CODEX, "[tui")
    write_config(tmp_path / "home" / CODEX, "[tui]")
    write_config(tmp_path / "source" / AGY, "{}")
    write_config(tmp_path / "home" / AGY, "{")

    assert run_check(tmp_path) == 1
    errors = capsys.readouterr().err
    assert f"Cannot read source.\n  Source: {tmp_path / 'source' / CODEX}" in errors
    assert f"Cannot read target.\n  Target: {tmp_path / 'home' / AGY}" in errors


def test_missing_source_for_existing_target(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_config(tmp_path / "home" / AGY, "{}")
    assert run_check(tmp_path) == 1
    assert f"Source: {tmp_path / 'source' / AGY}" in capsys.readouterr().err


def test_reports_both_invalid_files_in_one_pair(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_config(tmp_path / "source" / AGY, "{")
    write_config(tmp_path / "home" / AGY, "[")

    assert run_check(tmp_path) == 1
    errors = capsys.readouterr().err
    assert f"Source: {tmp_path / 'source' / AGY}" in errors
    assert f"Target: {tmp_path / 'home' / AGY}" in errors
