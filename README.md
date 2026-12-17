# Dotfiles

Personal dotfiles.

Currently targeting macOS and Linux (Debian 13).

## Installation

- **Linux:** Python 3.11 or newer must be available at `/usr/bin/python3`.
- **macOS:** Install Homebrew in its default location. Apple's command line
  tools may provide Python 3.9, which is too old for the Python scripts in this
  repo.

On a new machine, start with:

```sh
sh bootstrap.sh
```

On macOS, `bootstrap.sh` runs `brew install python3` if Homebrew's Python
is missing. On both platforms, it creates `~/.local/bin/python3` as a symlink
and runs `dotfiles.py` to link the contents of `home/` into your home directory.
It won't overwrite conflicting files.

For more details on `dotfiles.py`, see [here](docs/design/dotfiles.md).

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
