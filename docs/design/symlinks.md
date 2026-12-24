# symlinks.py

`symlinks.py` manages relative symlinks inside this repository. It checks
the links listed in `SYMLINKS` and can create any that are missing.

One source file or directory can have multiple destinations. For example,
agents that look for skills in different locations can share a single
skill directory. Each link gives the agent access to `SKILL.md` and any
supporting files.

The `check-symlinks` pre-commit hook runs the check before each commit.
It blocks commits with missing sources, missing links, or links that
point to the wrong target.

Designed for Linux and macOS with Python 3.11 or later. No third-party
dependencies are needed.

## Quick start

Run these commands from the repository root.

```sh
# Check every configured link without changing anything.
python3 symlinks.py

# Create missing links and their parent directories.
python3 symlinks.py --create
```

A successful check prints nothing. With `--create`, the script reports each
link it creates. Both commands exit with status 0 on success and 1 if
validation or creation fails. Errors go to standard error.

## Configuring links

Each key in `SYMLINKS` in [`symlinks.py`](../../symlinks.py) names a file or
directory. Its value lists the destinations where links belong. Write all
paths relative to the repository root.

For example, to share the Socratic Tutor skill with a second agent, add
its destination to the existing list. Here the second agent looks for
skills in `~/.example/skills/`.

```python
"agents/skills/socratic-tutor": [
    "home/.agents/skills/socratic-tutor",
    "home/.example/skills/socratic-tutor",
],
```

Run `python3 symlinks.py --create` and stage the new link and the change
to `symlinks.py`. Each destination is a single symlink to the directory.
Files added to the source later are immediately visible through both links.

Removing a destination from `SYMLINKS`
stops future checks for that link. The link stays on disk until you remove it.

## Examples

If the StyLua link is missing, `python3 symlinks.py` reports the paths as
they appear in `SYMLINKS`.

```text
Missing symlink.
  Source: stylua.toml
  Destination: home/.config/stylua/stylua.toml
```

Run `python3 symlinks.py --create` to restore it. The script calculates the
target from the directory containing the link. You can inspect the stored
value with `readlink`.

```sh
$ readlink home/.config/stylua/stylua.toml
../../../stylua.toml
```

If someone adds an extra `./` to that target, both commands report the
mismatch even though the link still reaches the same file.

```text
Incorrect symlink.
  Source: stylua.toml
  Destination: home/.config/stylua/stylua.toml
  Actual target: ../../.././stylua.toml
```

Inspect the existing link before removing it. Once the destination is free,
`--create` can recreate the link.

## Design principles

- **Keep links portable.** Configured paths must be relative, name an entry,
  and contain no `..` components. The stored target must match the exact
  relative path the script calculates. This lets you move the checkout
  without breaking the links.
- **Validate before writing.** Each source must resolve to a regular file
  or directory. Each destination must be unique. A path cannot serve as
  both a link and a parent directory. The script reports validation errors
  together and makes no changes if it finds any.
- **Check parents first.** Existing destination parents must be real
  directories. If a parent is a symlink, the script stops checking that
  branch so it never creates links through it.
- **Add only what's missing.** The script leaves correct links alone and
  refuses to replace files, directories, or incorrect links. Repeating a
  successful run leaves the filesystem unchanged.

If a write fails during creation, the script stops. Earlier changes remain
on disk.

## Pre-commit

The `check-symlinks` hook runs `python3 symlinks.py` on every commit once
pre-commit is installed for the checkout. It reads the full mapping and
takes no filenames. This catches a deleted link or source even when the
commit only deletes files.

Run `pre-commit run check-symlinks --all-files` to try the hook manually.
The check reads the filesystem, so an untracked link can pass locally.
Use `git status` to make sure you stage new links before committing.

For detailed examples, see the tests in [`tests/symlinks/`](../../tests/symlinks/).
