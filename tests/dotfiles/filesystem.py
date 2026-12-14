import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Directory:
    pass


@dataclass(frozen=True)
class File:
    content: str = ""


@dataclass(frozen=True)
class Symlink:
    target: str


FileSystemState = dict[str, Directory | File | Symlink]


def create_filesystem(root: Path, state: FileSystemState) -> None:
    """Create an explicit tree under an empty root, with parents before children."""
    for name, entry in sorted(state.items()):
        path = root / name
        if isinstance(entry, Directory):
            path.mkdir()
        elif isinstance(entry, File):
            path.write_text(entry.content, encoding="utf-8")
        else:
            path.symlink_to(entry.target)


def read_filesystem(root: Path) -> FileSystemState:
    """Read the tree without following symlinks, including dangling ones."""
    state: FileSystemState = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            state[name] = Symlink(os.readlink(path))
        elif path.is_dir():
            state[name] = Directory()
        elif path.is_file():
            state[name] = File(path.read_text(encoding="utf-8"))
        else:
            raise ValueError(f"Cannot snapshot unsupported filesystem entry: {path}")
    return state
