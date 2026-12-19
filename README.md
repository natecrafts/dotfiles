# Dotfiles

Personal dotfiles.

Currently targeting:

- macOS ARM64
- Linux Debian 13 x86-64

## Prerequisites

### Linux

- Python 3.11 or newer must be available at `/usr/bin/python3`.

### macOS

- Homebrew is installed.

## Installation

On a new machine, start with:

```sh
sh bootstrap.sh
```

The script creates a Python executable symlink at `~/.local/bin/python3`, which is used to run most scripts in this repo. It also runs `dotfiles.py` to install dotfiles.

- On macOS, `bootstrap.sh` runs `brew install python3` if Homebrew's Python is missing and use this Python version to create the symlink. This is because the default Python version on macOS is usually too old (Python3.9 when this was written, which reached EOL in October 2025).

For more details on `dotfiles.py`, see [the design doc](docs/design/dotfiles.md).

## Development

Create a virtual environment and install the test dependencies.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --group test
```

Run the tests:

```sh
.venv/bin/python -m pytest
```

`pre-commit` is required to run code quality tools.
