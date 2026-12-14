# dotfiles.py

`dotfiles.py` installs dotfiles from one or more source directories into your
home directory. It creates relative symlinks instead of copying files. Edit
`home/.config/editor.toml` in the repository and the change is immediately
visible through `~/.config/editor.toml`.

Designed for Linux and macOS with Python 3.11 or later. No third-party
dependencies are needed.

Use filenames that work on both platforms. For example, don't install
`Editor.toml` and `editor.toml` into the same directory. Many macOS filesystems
treat them as the same name. The installer doesn't check for this.

## Quick start

Run these commands from the repository root. Substitute your own source
directories for `home` and `linux`.

```sh
# Preview the installation without changing anything.
./dotfiles.py home --dry-run

# Install into your home directory.
./dotfiles.py home

# Combine shared settings with Linux-specific settings.
./dotfiles.py home linux

# Try the installation in a separate, existing directory.
mkdir destination
./dotfiles.py home linux --dest-dir destination
```

Both previews and installs report each source file and symlink. Real directories
are created as needed and reported only if something goes wrong.

## Examples

Suppose you have these files:

```text
home/.config/editor.toml
linux/.config/terminal.toml
destination/.config/personal.toml
```

- **Install one source.** `./dotfiles.py home --dest-dir destination`
  adds a link for `editor.toml` alongside `personal.toml`.
- **Combine two sources.** Run the command again with `linux` included:
  `./dotfiles.py home linux --dest-dir destination`. The installer
  keeps the editor link and adds the terminal link in the same directory:

```text
destination/
    .config/
        editor.toml   -> ../../home/.config/editor.toml
        personal.toml
        terminal.toml -> ../../linux/.config/terminal.toml
```

- **Restore a missing link.** If you delete `destination/.config/editor.toml`,
  repeating the two-source command recreates just that link. The other entries
  stay untouched.

## Excluding entries

List exact paths relative to the repository root in `dotfiles.toml`:

```toml
[ignore]
excluded_paths = ["home/README.md", "home/private"]
```

Installing `home` now skips `home/README.md` and the entire `home/private`
tree. `linux/README.md` is unaffected. Paths are literal, not glob patterns.
Excluding a path does not remove a previously installed link.

## Design principles

- **Add only what's missing.** The sources describe what must exist, not
  everything allowed in the destination. The installer never overwrites or
  deletes entries. Repeating a successful installation without changing the
  inputs leaves the filesystem unchanged. This is called idempotency.
- **Preserve the source layout.** Real directories become real directories.
  Files and symlinks get relative links to the source entries themselves.
  For example, if `home/themes` is a symlink to a directory, the installer
  links to `home/themes` rather than installing the files inside it.
- **Reject unexpected links.** This repository is the authority for the links
  it manages. An existing destination link must use the exact relative path
  the installer would create, even if another spelling points to the same file.
- **Validate before writing.** Source directories must be distinct and cannot
  contain one another. The destination must exist outside the sources. Every
  component of a supplied directory path must be a real directory, not a
  symlink. Invalid sources or incompatible destination entries prevent all
  changes.

A dry run performs the same checks without writing. It cannot guarantee that
writes will succeed. If a write fails during installation, earlier changes are
not rolled back.

For detailed examples, see the tests in [`tests/dotfiles/`](../../tests/dotfiles/).
